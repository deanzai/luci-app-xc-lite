import unittest
from pathlib import Path
from docker.app.generator import generate_xray_config

REPO_ROOT = Path(__file__).resolve().parent.parent

class TestRoutingModeAndTproxyRemoval(unittest.TestCase):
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
            "socks_port": 7890,
            "http_port": 10809
        }
        cfg = generate_xray_config(settings, self.nodes_data, self.node)

        # Inbounds must strictly be socks-in and http-in only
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

    def test_global_routing_mode_with_fixed_proxy(self):
        settings = {
            "routing_mode": "global",
            "socks_port": 7890,
            "http_port": 10809
        }
        cfg = generate_xray_config(settings, self.nodes_data, self.node)

        # Inbounds must strictly remain standard SOCKS + HTTP
        inbound_tags = [ib["tag"] for ib in cfg["inbounds"]]
        self.assertIn("socks-in", inbound_tags)
        self.assertIn("http-in", inbound_tags)
        self.assertNotIn("tproxy-in", inbound_tags)
        self.assertNotIn("dns-in", inbound_tags)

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

    def test_xc_init_script_defensive_cleanup(self):
        init_file = REPO_ROOT / "root" / "etc" / "init.d" / "xc"
        content = init_file.read_text(encoding="utf-8")
        self.assertIn("cleanup_legacy_tproxy", content)
        self.assertIn("nft delete table inet xray_tproxy", content)
        self.assertIn("ip rule del fwmark 1 lookup 100", content)
        self.assertIn("ip route flush table 100", content)
        self.assertNotIn("start_tproxy", content)

    def test_xc_cli_settings_and_status(self):
        xc_file = REPO_ROOT / "root" / "usr" / "bin" / "xc"
        content = xc_file.read_text(encoding="utf-8")
        self.assertIn('routing_mode = "rule"', content)
        self.assertNotIn('tproxy_enabled', content)
        self.assertNotIn('tproxy_port', content)
        self.assertNotIn('tproxy-in', content)
        self.assertNotIn('dns-in', content)

if __name__ == "__main__":
    unittest.main()
