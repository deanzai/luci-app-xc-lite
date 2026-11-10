# luci-app-xc — Xray 节点切换与分流管理器 (OpenWrt LuCI Web 插件)

`luci-app-xc` 是运行在 OpenWrt / ImmortalWrt 路由器上的轻量级 Xray 客户端 Web 管理插件。它严格遵循 OpenWrt 官方现代 LuCI 规范开发，把多个 VLESS REALITY 和本地 NaiveProxy SOCKS 节点统一管理，提供直观的 Web 控制面板与强大的命令行工具。

## 核心特性

- **现代 LuCI Web 控制台**：基于 OpenWrt 21.02+ / 22.03+ / 23.05+ / 24.10 现代 JavaScript 视图与 rpcd 架构，无需刷新页面即可实现实时动态交互；主界面直观展示插件版本号。
- **全体系 UCI 统筹持久化**：遵循 OpenWrt 官方标准配置规范，将节点与全局运行参数收敛于 `/etc/config/xc`，支持固件升级无损保留配置 (`sysupgrade`)。
- **保护 Flash 寿命 (tmpfs 内存盘)**：生成的 Xray 运行时配置直接写入内存盘 `/var/etc/xc/config.json`，消除频繁切换节点造成的闪存磨损隐患，同时提供兼容软链接。
- **系统日志级别与连接流水智能控制**：
  - 深度联动 Xray 的 `access` 与 `loglevel` 机制；
  - 日常使用选择 `warning` 自动静默连接流水，彻底消除系统日志 (`logread`) 刷屏；
  - 故障排查时选择 `info` 实时捕获每笔连接来源、域名嗅探与路由分流走向 (`[socks-in -> proxy]`)；
  - 保存全局配置自动平滑重载 Xray 核心生效，无需手动重启。
- **手动切换指定节点**：一键切换出口节点，自动执行 Xray 配置校验、平滑重启服务、双端口健康检查；遇异常自动回滚上一配置。
- **可视化节点管理**：
  - 支持 **VLESS REALITY**（SNI、Public Key、Short ID、Fingerprint、Flow xtls-rprx-vision）及 **NaiveProxy SOCKS5** 协议节点。
  - 在 Web 界面直接**添加新节点**、编辑参数与删除节点。
- **全链路代理测速**：
  - 支持**手动刷新全部测速**及**单节点独立测速**。
  - 为节点生成独立临时监听并向真实目标（默认 `gstatic.com/generate_204`）请求，测量真实代理链毫秒级延迟，非单纯 TCP ping。
- **固定分流与兜底机制**：
  - `proxy` 固定承担 OpenAI, YouTube, Twitter, Telegram, Google, Netflix 等 geosite 分流。
  - 当前手动选择的节点（`proxy-selected`）承担普通海外流量与最终 fallback。
  - 严格的 DNS 防泄露：DoH (1.1.1.1) 查询经代理发送，禁用本地 DNS fallback。
- **双入站端口支持**：
  - `0.0.0.0:7890` (SOCKS5 / SOCKS5h)
  - `0.0.0.0:10809` (HTTP 代理)

---

## 插件界面效果预览

可以在本地双击打开项目中的 `preview.html` 文件，直接体验 Web 交互效果。

---

## 项目结构 (标准 LuCI 规范)

```text
luci-app-xc-lite/
├── Makefile                               # OpenWrt 官方包构建规则 (v1.0.24-1)
├── build.sh                               # 自动化构建打包脚本 (生成 IPK 与 APK)
├── preview.html                           # 交互式 Web UI 原型预览
├── htdocs/
│   └── luci-static/
│       └── resources/
│           └── view/
│               └── xc/
│                   └── overview.js        # 现代 LuCI JS 客户端前端渲染视图
├── root/
│   ├── etc/
│   │   ├── config/
│   │   │   └── xc                         # UCI 配置文件 (全局参数与节点配置中枢)
│   │   ├── init.d/
│   │   │   └── xc                         # OpenWrt procd 守护进程管理脚本
│   │   ├── uci-defaults/
│   │   │   └── 80_luci-app-xc             # 安装后初始化、权限与自动迁移脚本
│   │   └── xc/
│   │       ├── settings.example.json      # 运行设置模板
│   │       └── nodes.example.json         # 节点清单模板
│   └── usr/
│       ├── bin/
│       │   └── xc                         # 核心 CLI 管理脚本 (支持内存盘配置生成与平滑回滚)
│       ├── lib/
│       │   └── lua/
│       │       └── luci/
│       │           ├── controller/
│       │           │   └── xc.lua         # LuCI 控制器与无阻塞无死锁管道保护
│       │           └── view/
│       │               └── xc/
│       │                   └── overview.htm # LuCI 模板视图 (老版本兼容与现代化防遮挡)
│       ├── libexec/
│       │   └── rpcd/
│       │       └── luci.xc                # rpcd 后端微服务脚本 (提供 Web RPC 接口与平滑重载)
│       └── share/
│           ├── acl.d/
│           │   └── luci-app-xc.json       # LuCI ACL 安全权限声明
│           └── luci/
│               └── menu.d/
│                   └── luci-app-xc.json   # LuCI Web 菜单项声明 (挂载至 服务 > xc 节点分流)
├── scripts/
│   ├── verify.sh                          # 自动化先验后发质量门禁脚本 (本地 + Staging 双道门禁)
│   └── release.sh                         # 全量灰度发布与生产同步流水线脚本
├── po/                                    # 国际化语言包 (i18n)
├── examples/                              # 配置示例
├── docs/                                  # 架构文档与测试规范
└── README.md
```

---

## 编译与安装指南

### 方式一：在 OpenWrt 源码树中编译

1. 将本仓库下载或克隆至 OpenWrt 源码的 `package` 目录：
   ```sh
   git clone https://github.com/deanzai/luci-app-xc-lite.git package/luci-app-xc
   ```
2. 进入 OpenWrt 编译配置：
   ```sh
   make menuconfig
   ```
3. 在菜单中勾选：
   ```text
   LuCI --->
     3. Applications --->
       <*> luci-app-xc......... LuCI Web interface for xc (Xray node switcher)
   ```
4. 执行编译：
   ```sh
   make package/luci-app-xc/compile V=s
   ```
5. 将编译生成的 `.ipk` 或 `.apk` 包传输至路由器并安装。

### 方式二：手动直接部署至路由器

将仓库中的文件按层级拷贝至路由器的对应目录：
```sh
# 复制控制与服务文件
cp -r root/* /
cp -r htdocs/* /

# 设置执行权限
chmod +x /usr/bin/xc /usr/libexec/rpcd/luci.xc /etc/init.d/xc-xray

# 重启 rpcd 与 uhttpd
/etc/init.d/rpcd restart
/etc/init.d/uhttpd restart
```

---

## 命令行用法 (CLI)

除了在 LuCI 网页端操作外，底层的 `xc` 命令依然完整保留并获得增强：

```sh
xc status        # 输出当前服务运行状态 (JSON)
xc list          # 列出所有节点、类型及完整代理链延迟
xc <id>          # 切换出口到指定编号节点 (例如: xc 1)
xc switch <id>   # 同上
xc probe <id>    # 独立探测指定节点的延迟 (输出 JSON)
xc current       # 查看当前生效的节点
xc test          # 检查 SOCKS5h 和 HTTP 出口连通性
xc rollback      # 恢复上一份配置
```

---

## 质量自测套件与先验后发门禁 (Quality Gate & Testing)

本项目建立了严密的分层自测与发布门禁工作流，严格禁止未经测试的代码直接发布上线：

```text
[代码修改] ──► [本地规范与沙箱自测 (verify.sh --local)] ──► [自动构建编译 (build.sh)]
                  │ (全部 PASS)                               │
                  ▼                                           ▼
[同步生产路由器] ◄── (全部 PASS) ── [Staging 验证机真机回归 (verify.sh --staging)]
```

### 1. 运行本地自动化自测 (Local Tests)
在开发过程中随时执行本地快速检查（包含 CRLF 换行校验、Lua 语法编译、依赖项静态检查、模态框防遮挡规则、RPCD 沙箱模拟）：
```sh
./scripts/verify.sh --local
```

### 2. 运行 Staging 预发布机真机回归测试 (Staging Live Tests)
对预发布测试路由器执行真实网络探活与组件回归测试：
```sh
./scripts/verify.sh --staging
```

### 3. 一键流水线发布 (Release Pipeline)
通过受控脚本完成「本地检查 -> 构建打包 -> Staging 预演验收 -> 生产同步」全流程：
```sh
./scripts/release.sh
```

---

## 版本历史与更新日志 (Changelog)

### [v1.0.26-1] - 2026-11-10
#### 架构精简与稳定性加固：彻底下线透明代理 (TPROXY) 并引入防火墙防御性清理
- **彻底屏蔽并下线透明代理 (TPROXY) 功能**：
  - 前端界面彻底移除 TPROXY 复选框与端口配置表单，顶部状态栏移除透明代理与 DNS 端口显示；
  - 核心生成引擎与 CLI 彻底下线 `tproxy-in`（12345）与 `dns-in`（1053）等接管入站，恢复标准 SOCKS5 与 HTTP 客户端代理服务；
  - 完整保留「路由运行模式」（规则分流与全局代理切换），继续为 SOCKS5/HTTP 代理提供智能分流；
- **引入存量网络防火墙防御性清理**：
  - 启动与停止服务时自动检测并清退旧版本可能残留的 `table inet xray_tproxy` 与策略路由（table 100），杜绝升级后的规则冲突与断网隐患；
  - 清理 UCI 模板中废弃的 `tproxy_enabled` 等冗余选项。

---

### [v1.0.25-1] - 2026-11-04
#### 交互与稳定性优化：根治全局设置保存卡死、TPROXY 复选框状态失效与自动刷新
- **彻底根治 TPROXY 与启用状态 Checkbox 状态反转/常显打勾缺陷**：
  - 修复 LuCI `dom.js` 底层将布尔值 `false` 错误转为 `setAttribute('checked', 'false')` 导致的 DOM 布尔属性解析陷阱，规范属性声明并显式驱动 DOM `.checked` 状态；
- **重构保存全局设置服务重载与生效流程**：
  - 保存 UCI 配置后立即调用核心生成引擎重新渲染运行时配置文件，并通过 init 脚本极速平滑重载（<0.5s），彻底移除误调用导致回滚与超时阻塞的慢探针逻辑；
- **引入保存设置模态交互与防死锁保护**：
  - 保存时弹出动态加载模态框，提供【关闭提示 (后台继续处理)】自救按钮与 8 秒兜底超时保护；
  - 增加全链路 Promise `.catch()` 异常捕获，彻底消除按钮置灰且无提示的假死现象；
  - 保存成功后延迟 800ms 自动平滑重载页面，确保配置与状态指示 100% 刷新到最新数据。

---

### [v1.0.24-1] - 2026-11-04
#### 容灾优化：修复跨国 REALITY 远端节点冷启动握手超时致回滚问题
- **优化健康检查与握手等待窗口**：
  - 针对跨国远端节点（如北美 REALITY，物理延迟 >160ms，首包建立 TLS 1.3 握手及 Xray 规则加载耗时约 1.5~2s），将单次健康探测超时从 2s 宽松放宽为 4s；
  - 轮询等待次数调整为 15 次，留出充分的 Xray 规则解析（3~4s）与跨国远端握手窗口；
  - 彻底解决由于等待窗口过于苛刻导致的“远端节点正常却误报健康检查失败并回滚”问题；
  - 实测切换至 `reality-us` 一次性平滑通过，出口 IP 正确更新为目标节点公网 IP。

---

### [v1.0.23-1] - 2026-10-29
#### 交互与稳定性优化：彻底修复切换节点弹窗卡死与自动刷新
- **彻底根治切换节点弹窗不自动关闭与刷新缺陷**：
  - 前端异步 RPC 增加 `.catch()` 全链路异常捕获与保底机制，杜绝因请求超时或异常导致 `ui.hideModal()` 不被调用的死锁；
  - 弹窗增加人性化【关闭提示 (后台继续处理)】自救按钮与旋转动态图标，允许用户随时主动关闭；
  - 无论成功、失败或超时，弹窗均会自动关闭并抛出对应状态通知，并在合适延时（成功 600ms，失败 2500ms）自动平滑刷新页面，彻底告别手动 F5 刷新；
  - 后端优化健康检查轮询机制（从 25 次缩短至 8 次，单次超时 2 秒），将最坏回滚耗时严格压减在 15 秒内，彻底避免击穿 Web 端的 30 秒 HTTP 网关超时。

---

### [v1.0.22-1] - 2026-10-29
#### 核心修复：DNS 防泄露加固（海外 DoH 全局兜底）
- **根除 DNS 泄露隐患**：
  - 彻底移除 `dns.servers` 中作为无条件回退的本地 `"localhost"`，杜绝未命中域名被默认送入本地 dnsmasq 直连运营商解析；
  - 将 `https://1.1.1.1/dns-query` (Cloudflare DoH) 提升为**无域名限制的全局默认兜底服务器**，并通过 `dns-proxy` 标签强制走代理加密传输；
  - 国内 DNS（`223.5.5.5`）严格限制于 `geosite:cn` 域名与 `geoip:cn` 预期 IP，实现国内最优 CDN 与海外绝对零泄露兼得；
  - 完美通过各大 DNS Leak 检测平台测试（如 `dnsleaktest.com`、`ipleak.net`）。

---

### [v1.0.21-1] - 2026-10-29
#### 架构升级：官方推荐标准智能双分流 DNS (Smart Dual-Split DNS)
- **智能双分流 DNS 架构集成**：
  - 参照 Xray 官方现代规范（Split DNS），在生成器与 CLI (`/usr/bin/xc`) 中深度集成双分流 DNS 体系；
  - **国内 DNS 专属分流**：绑定 `223.5.5.5`（阿里公共 DNS），关联 `geosite:cn` 与 `geoip:cn` expectIPs，直连国内出站，彻底解决国内域名 CDN 解析劣化问题；
  - **海外安全 DoH 分流**：绑定 `https://1.1.1.1/dns-query` (Cloudflare DoH)，关联 `geosite:geolocation-!cn`、`geosite:openai`、`geosite:google` 等海外大厂域名，打上 `dns-proxy` 标签走主活动代理，零 DNS 泄露与防运营商劫持；
  - **启用 `domainStrategy: "IPIfNonMatch"`**：彻底根治国内冷门/生僻网站未收录在 `geosite:cn` 时误走海外代理的问题，先匹配域名规则，未命中时通过国内 DNS 智能反查真实 IP 并比对 `geoip:cn` 精准直连；
  - **短路性能优化**：路由规则中将 `geosite:cn` 调整至 `geoip:cn` 之前，常见国内网站瞬间域名命中直连，避免冗余 DNS 往返耗时；
  - **测试覆盖强化**：新增 `tests/test_split_dns_config.py` 自动化测试套件，全面核查双分流结构与路由优先级。

---

### [v1.0.20-1] - 2026-10-28
#### Bug 修复 & 新增功能
- **Bug 修正（上传核心更新重载端口状态平滑就绪）**：
  - 修复上传核心更新重载服务后，前端界面瞬间刷新导致代理端口状态闪烁显示红色“未监听”，需手动刷新后才显示绿色的问题；
  - 后端在解压安装核心后增加端口监听同步探测保底；
  - 前端界面升级为平滑监听轮询（SOCKS5 7890 端口 LISTEN 确认机制），在核心完成初始化并确保持久就绪后再平滑重载页面，杜绝红灯闪烁。
- **新增功能（常规 Xray 节点链接批量导入）**：
  - 支持常见 Xray 节点分享链接及订阅内容解析与导入，支持 `vless://`, `vmess://`, `trojan://`, `ss://`, `socks5://` 等常规协议；
  - CLI 新增 `xc import "<url|text>"` 命令行批量导入接口；
  - rpcd 后端与 LuCI Controller 统一注册 `import_nodes` 接口；
  - Web 界面新增「📥 导入节点链接」模态弹窗，支持多行批量输入与自动递增分配节点编号 (ID)，即导即测即用。
- **安全加固与现代 LuCI 规范化重构 (Modern Architecture & Hardening)**：
  - **消除命令注入（RCE）高危隐患**：`rpcd/luci.xc` 对 `switch_fixed_node` 严格实行白名单校验与安全格式化，彻底杜绝 Shell 命令注入；
  - **上传端点强鉴权与 CSRF 防护**：`controller/xc.lua` 仅保留大文件上传端点，施加 `sysauth = "root"` 与 Session Token 多通道校验；
  - **精细化 ACL 权限控制**：`acl.d/luci-app-xc.json` 彻底废除 `*` 通配符，精确分离 `read` 与 `write` 接口，移除直接文件级写入权限；
  - **代码净化与现代化收敛**：彻底删除历史遗留的 `luasrc/` 废弃代码与冗余 Controller API，前端全面归一至纯原生 JavaScript View (`overview.js`)；
  - **Makefile 规范化**：补齐 `+luci-base` 依赖，规范化 `uci-defaults` 开机执行逻辑；
  - **子 Agent 深度审计与真机实测**：全量代码均通过专门审查子 Agent 的静态字节码与逻辑核查，真机注入测试 100% 成功拦截，端到端功能验证通过。

---

### [v1.0.19-1] - 2026-10-28
#### 核心修复 & 双节点容灾重构
- **解除固定节点导致的活动节点切换死锁**：
  - 修复 `select_node` 切换活动节点时，健康检查（`gstatic.com`）命中常用大站固定分流规则，因固定节点故障导致健康检查超时触发强制配置回滚的致命缺陷；
  - 引入路由安全白名单直通机制：`health_url` 与 `probe_url` 域名强制直通 `proxy-selected`，确保活动节点切换不受固定分流节点故障影响。
- **固定节点智能降级与独立控制 (Fallback & Dual-Node Control)**：
  - 新增 `xc fixed <id>` 与 `xc fixed auto`（或 `xc fixed 0`）核心命令：支持手动切换固定分流节点，或设置为 `auto` 自动跟随当前活动节点；
  - 核心生成引擎新增自动降级：当固定节点未配置或不存在时，常用分流（OpenAI, YouTube, Google 等）自动无缝降级由当前活动节点接管，杜绝服务瘫痪；
  - CLI `xc current` 全面升级为双节点可视化显示（如 `Active: 2 | Fixed: auto`）；
  - rpcd 后端（`/usr/libexec/rpcd/luci.xc`）新增 `switch_fixed_node` 方法并在 ubus 注册。
- **根治探针假阳性误报**：
  - 彻底移除对活动节点复用 7890 主代理端口的测速逻辑，杜绝测速流量被主路由分流引向固定节点造成的假阳性误报；所有节点统一使用隔离微型实例独立直测。

---

### [v1.0.18-1] - 2026-09-14
#### Bug 修复 & 前端稳健性加固
- **修复 LuCI RPC 解包与前端渲染致命异常**：
  - **修复 `rpc.declare` 导致节点列表被解构破坏的严重缺陷**：LuCI 现代前端底层 `rpc.js` 在处理含有字段声明的 `expect` 对象时，会将返回结果解包为其首个键值（原 `expect: { version: 1, ... }` 导致 `callGetNodes()` 返回标量 `1` 从而使节点数组变为空）。将 `expect` 修正为 `{}`，并添加 `filter` 稳健防御处理；
  - **修复严格模式下 `isRunning` 变量未声明 ReferenceError 异常**：在 `renderNodeTable` 开头明确声明 `var isRunning = Boolean(status && status.running);`，根治浏览器因抛出 `Uncaught ReferenceError: isRunning is not defined` 阻断整个页面表格渲染的缺陷；
  - **全链路实测验证**：已在生产设备上完整验证节点渲染、状态指示、固定分流标记及单节点/全部测速全功能。

---

### [v1.0.17-1] - 2026-09-14
#### 新增特性 & Bug 修复
- **直接添加 `config.json` 自动解析导入与逆向节点恢复**：
  - 彻底修复“设备上直接放置/添加 `config.json` 且 Xray 已正常运行，但 Web 插件端看不到任何节点信息”的严重缺陷；
  - 在 `rpcd/luci.xc` 与核心 CLI `xc` 中新增 `extract_nodes_from_config()` 自动解析引擎；
  - 启动或访问 Web 界面时，若发现 UCI 尚未录入节点，自动从 `/var/etc/xc/config.json` 或 `/etc/xc/config.json` 中逆向提取全部出站节点（涵盖 VLESS REALITY / TLS、VMess、Trojan、Shadowsocks、SOCKS5 等协议）；
  - 将解析出的节点自动导入并持久化至 UCI (`/etc/config/xc`) 与兼容 `nodes.json`，自动设置首选固定分流节点，实现零配置即插即用（Zero-Config Auto-Discovery）。

---

### [v1.0.16-1] - 2026-09-14
#### 新增特性 & 架构重构
- **开机自启与配置动态自愈引擎**：
  - 修复设备重启后因 `/var` 内存盘（tmpfs）清空导致的软链接死链与 Procd 启动失败问题；
  - CLI 新增 `xc generate [path] [id]` 核心命令，设备冷启动无配置时自动从持久化 UCI 配置渲染出标准 Xray `config.json`；
  - CLI 新增 `xc enable` 与 `xc disable` 服务自启注册与注销命令；
  - 完善 `/etc/init.d/xc` 守护脚本，增加死链自动清理、无配置自愈拉起保底机制，并规范 Procd 触发器为 `procd_add_reload_trigger "xc"`；
  - 修复 `80_luci-app-xc` 与 `95-xc` 接口热插拔脚本中的 UCI 变量路径（统一收敛至 `xc.main.enabled`）。
- **前端选项卡纯原生重构与防卡死加固**：
  - 彻底废弃传统 LuCI 的 `<a>` 标签与 `.cbi-tabmenu` 结构，重构为独立的纯原生 `<button type="button" class="xc-tab-btn">` 组件；
  - 彻底杜绝 Argon 等现代 LuCI 主题全局页面跳转 Loading 遮罩层对快速 Tab 切换的误拦截，根治多次点击选项卡导致界面假死、必须按 Ctrl+F5 刷新的严重体验缺陷；
  - 在选项卡切换逻辑中增加事件冒泡阻断 (`stopPropagation`) 与防御性残留遮罩层清退机制；
  - 对全局模态框与隐藏容器强化 `pointer-events: none !important;` 样式，消除隐形遮罩拦截。
- **全局自启 Web 开关**：
  - 在 Web 界面「全局基础设置」表单首项增加「**启用服务与开机自启**」复选框，保存时直接联动系统自启软链接 (`/etc/rc.d/S95xc`) 与后台运行状态。

---

### [v1.0.15-1] - 2026-09-09
- **UCI 统筹持久化规范**：将节点配置与全局运行参数统一收敛至 `/etc/config/xc`，原生支持 OpenWrt `sysupgrade` 固件升级无损保留配置；
- **Flash 闪存寿命保护**：运行时配置落盘于 `/var/etc/xc/config.json` 内存盘（tmpfs），杜绝频繁切节点磨损路由存储芯片；
- **版本标识直观呈现**：Web 头部与状态面板引入插件版本标识（Badge 与运行状态统计）；
- **系统日志智能联动**：联动 Xray 日志级别，`warning` 消除 `logread` 刷屏，`info` 输出完整路由分流与域名嗅探走向。

---

### [v1.0.14-1] - 2026-09-07
- **测速性能与并发优化**：支持单节点独立测速与全局并发测速，优化测速任务响应与临时入站端口回收；
- **自动化测试门禁体系**：引入 `verify.sh` 本地语法/沙箱自测与 Staging 真机端到端自动化验收流水线。

---

### [v1.0.8-1] ~ [v1.0.13-1] - 2026-09-05
- **核心与规则资产管理**：支持 Web 界面上传自定义 Xray-core 二进制与 GeoIP/GeoSite 规则文件；
- **多格式归档支持**：新增对 `.zip` 与 `.tar.gz` 压缩包的自动解压、架构校验与软链接挂载能力。

---

### [v1.0.7-1] - 2026-09-03
- **多核心来源切换**：支持系统内置核心与自定义核心一键切换；
- **生命周期控制**：完善后台进程守护与服务热重启管理。

---

### [v1.0.0-1] ~ [v1.0.6-1] - 2026-09-01
- **项目初始化**：底层 `xc` CLI 核心演进为标准 OpenWrt LuCI Web 插件（支持现代 JavaScript 视图与经典 21.02/QWRT 视图兼容）。

---

## 许可证

[MIT License](LICENSE)

