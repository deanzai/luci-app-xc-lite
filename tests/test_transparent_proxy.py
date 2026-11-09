import unittest
from pathlib import Path
from docker.app.generator import generate_xray_config

REPO_ROOT = Path(__file__).resolve().parent.parent

class TestTransparentProxyAndGlobalRouting(unittest.TestCase):
    def setUp(self):
        self.node = {
            "id": 1,
            "type": "VLESS REALITY",
            "server": "104.224.159.174",
            "port": 443,
            "uuid": "test-uuid",
            "flow": "xtls-rprx-vision",
            "sni": "na95.778688.xyz",
            "public_key": "pubkey",
            "short_id": "sid"
        }
        self.fixed_node = {
            "id": 2,
            "type": "SOCKS5",
            "server": "127.0.0.1",
            "port": 45321,
            "name": "FixedNode"
        }
        self.nodes_data = {
            "fixed_proxy_id": 2,
            "nodes": [self.node, self.fixed_node]
        }

    def test_default_rule_mode_without_tproxy(self):
        settings = {
            "routing_mode": "rule",
            "tproxy_enabled": "0",
            "socks_port": 7890,
            "http_port": 10809
        }
        cfg = generate_xray_config(settings, self.nodes_data, self.node)

        # Inbounds must only be socks-in and http-in
        inbound_tags = [ib["tag"] for ib in cfg["inbounds"]]
        self.assertIn("socks-in", inbound_tags)
        self.assertIn("http-in", inbound_tags)
        self.assertNotIn("tproxy-in", inbound_tags)
        self.assertNotIn("dns-in", inbound_tags)

        # Outbounds must not have dns-out
        outbound_tags = [ob["tag"] for ob in cfg["outbounds"]]
        self.assertNotIn("dns-out", outbound_tags)

        # Split DNS active
        self.assertEqual(len(cfg["dns"]["servers"]), 2)
        self.assertFalse(cfg["dns"]["disableFallback"])

        # CN direct rules must exist
        rule_directs = [r for r in cfg["routing"]["rules"] if r.get("outboundTag") == "direct"]
        has_cn_domain = any("geosite:cn" in r.get("domain", []) for r in rule_directs)
        has_cn_ip = any("geoip:cn" in r.get("ip", []) for r in rule_directs)
        self.assertTrue(has_cn_domain)
        self.assertTrue(has_cn_ip)

    def test_tproxy_inbounds_and_dns_outbound(self):
        settings = {
            "routing_mode": "rule",
            "tproxy_enabled": "1",
            "tproxy_port": 12345,
            "dns_port": 1053,
            "socks_port": 7890,
            "http_port": 10809
        }
        cfg = generate_xray_config(settings, self.nodes_data, self.node)

        # Verify inbounds
        inbounds_by_tag = {ib["tag"]: ib for ib in cfg["inbounds"]}
        self.assertIn("tproxy-in", inbounds_by_tag)
        self.assertIn("dns-in", inbounds_by_tag)

        tp = inbounds_by_tag["tproxy-in"]
        self.assertEqual(tp["listen"], "0.0.0.0")
        self.assertEqual(tp["port"], 12345)
        self.assertEqual(tp["protocol"], "dokodemo-door")
        self.assertEqual(tp["settings"]["network"], "tcp,udp")
        self.assertTrue(tp["settings"]["followRedirect"])
        self.assertEqual(tp["streamSettings"]["sockopt"]["tproxy"], "tproxy")

        dns_in = inbounds_by_tag["dns-in"]
        self.assertEqual(dns_in["port"], 1053)
        self.assertEqual(dns_in["protocol"], "dokodemo-door")
        self.assertEqual(dns_in["settings"]["address"], "1.1.1.1")
        self.assertEqual(dns_in["settings"]["port"], 53)

        # Verify outbound and routing rule
        outbound_tags = [ob["tag"] for ob in cfg["outbounds"]]
        self.assertIn("dns-out", outbound_tags)

        first_rule = cfg["routing"]["rules"][0]
        self.assertEqual(first_rule.get("inboundTag"), ["dns-in"])
        self.assertEqual(first_rule.get("outboundTag"), "dns-out")

    def test_global_routing_mode_with_fixed_proxy(self):
        settings = {
            "routing_mode": "global",
            "tproxy_enabled": "1",
            "tproxy_port": 12345,
            "dns_port": 1053
        }
        cfg = generate_xray_config(settings, self.nodes_data, self.node)

        # DNS: clean foreign DoH only, disableFallback True
        dns_servers = cfg["dns"]["servers"]
        self.assertEqual(len(dns_servers), 1)
        self.assertEqual(dns_servers[0]["address"], "https://1.1.1.1/dns-query")
        self.assertTrue(dns_servers[0]["skipFallback"])
        self.assertTrue(cfg["dns"]["disableFallback"])

        # Routing rules: NO geosite:cn or geoip:cn
        rules = cfg["routing"]["rules"]
        for r in rules:
            if "geosite:cn" in r.get("domain", []):
                self.fail("geosite:cn should not be in global routing rules")
            if "geoip:cn" in r.get("ip", []):
                self.fail("geoip:cn should not be in global routing rules")

        # Routing rules: Private CIDRs must still be direct
        private_direct = any("192.168.0.0/16" in r.get("ip", []) and r.get("outboundTag") == "direct" for r in rules)
        self.assertTrue(private_direct, "Private CIDR must remain direct in global mode")

        # Routing rules: Fixed proxy for OpenAI/YouTube must be retained
        fixed_proxy_rule = next((r for r in rules if "geosite:openai" in r.get("domain", [])), None)
        self.assertIsNotNone(fixed_proxy_rule)
        self.assertEqual(fixed_proxy_rule["outboundTag"], "proxy")

        # Fallthrough to proxy-selected
        network_rule = next((r for r in rules if r.get("network") == "tcp,udp"), None)
        self.assertIsNotNone(network_rule)
        self.assertEqual(network_rule["outboundTag"], "proxy-selected")

    def test_xc_init_script_tproxy_lifecycle(self):
        init_file = REPO_ROOT / "root" / "etc" / "init.d" / "xc"
        content = init_file.read_text(encoding="utf-8")
        self.assertIn("start_tproxy", content)
        self.assertIn("stop_tproxy", content)
        self.assertIn("table inet xray_tproxy", content)
        self.assertIn("ip rule add fwmark 1 lookup 100", content)
        self.assertIn("ip route add local 0.0.0.0/0 dev lo table 100", content)
        self.assertIn("tproxy to :${tproxy_port}", content)
        self.assertIn("redirect to :${dns_port}", content)

    def test_xc_cli_settings_and_status(self):
        xc_file = REPO_ROOT / "root" / "usr" / "bin" / "xc"
        content = xc_file.read_text(encoding="utf-8")
        self.assertIn('routing_mode = "rule"', content)
        self.assertIn('tproxy_enabled = "0"', content)
        self.assertIn('tproxy_port = 12345', content)
        self.assertIn('dns_port = 1053', content)
        self.assertIn('tproxy-in', content)
        self.assertIn('dns-in', content)
        self.assertIn('dns-out', content)

if __name__ == "__main__":
    unittest.main()
