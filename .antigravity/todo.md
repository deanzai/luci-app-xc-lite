# 任务进度看板 (Todo Tracker)

- 任务目标：彻底移除透明代理（TPROXY）功能模块及前端网页显示，保留路由模式切换（规则分流 vs 全局代理），并提供存量网络防火墙防御性清理
- 规范依据：`strict-todo-tracker` 协议

## 任务拆解与状态

- [x] **Step 1: 任务初始化与立项看板**
  - 目标：初始化 `.antigravity/todo.md`，明确原子任务与验证标准。
  - 验证标准：看板文件成功落盘，任务拆分粒度达到具体文件与函数。

- [x] **Step 2: 前端视图与表单清理 (`htdocs/luci-static/resources/view/xc/overview.js`)**
  - 目标：
    1. 移除顶部运行状态监听汇总中的 TPROXY 与 DNS 端口状态字符串拼接；
    2. 移除设置区块中「透明代理服务 (TPROXY)」复选框、TPROXY 端口与 DNS 端口配置输入框；
    3. 移除保存全局设置 payload 中的 `tproxy_enabled`、`tproxy_port`、`dns_port` 字段。
  - 验证标准：静态检查与前端渲染测试无报错，前端 DOM 中不再存在任何 TPROXY 元素。

- [x] **Step 3: 服务启动脚本与网络防御性清理 (`root/etc/init.d/xc`)**
  - 目标：
    1. 删除 `start_tproxy()` 函数与 nftables 规则注入；
    2. 将 `stop_tproxy()` 重构为通用的存量清理函数，确保服务启动/停止时无条件清理可能残留的 `table inet xray_tproxy` 和 table 100 策略路由；
    3. `start_service()` 中不再读取 `tproxy_enabled` 和启动 tproxy。
  - 验证标准：Shell 语法检查通过，服务启动和停止时不产生任何 nftables tproxy 表。

- [x] **Step 4: 核心生成引擎与 CLI 状态清理 (`root/usr/bin/xc` & `docker/app/generator.py`)**
  - 目标：
    1. 从默认设置与核心配置生成函数中移除 `is_tproxy` 分支（移除 `tproxy-in`、`dns-in` 入站与 `dns-out` 出站生成）；
    2. 从 `xc status` 中移除 `tproxy_listening` 与 `dns_listening` 探测。
  - 验证标准：`xc generate` 生成的 JSON 配置仅包含 SOCKS 与 HTTP 入站，不再有 12345/1053 端口。

- [x] **Step 5: UCI 默认配置与 RPCD 模块清理 (`root/etc/config/xc` & `root/usr/libexec/rpcd/luci.xc`)**
  - 目标：
    1. 从 `/etc/config/xc` 模板中移除 `option tproxy_enabled`、`option tproxy_port`、`option dns_port`；
    2. 从 `luci.xc` 的 `DEFAULT_SETTINGS` 与 RPCD 接口中清理废弃字段。
  - 验证标准：`ubus call luci.xc get_settings` 输出中不再包含废弃 tproxy 字段。

- [x] **Step 6: 自动化测试套件适配与本地全量验证**
  - 目标：
    1. 适配 `tests/` 目录下受影响的单测文件（`test_transparent_proxy.py`、`test_status.js`、`test_modern_ui.js` 等）；
    2. 执行本地自动化测试套件，确保通过。
  - 验证标准：测试套件 100% PASS。

- [x] **Step 7: 编译打包、真机部署与验收**
  - 目标：
    1. 编译生成新版 IPK 并下载到本地留档；
    2. 部署到 192.168.93.94 路由器，验证界面无 TPROXY 相关内容，保存全局设置正常。
  - 验证标准：真机 Web 页面展示完美，无残留规则，功能正常。
