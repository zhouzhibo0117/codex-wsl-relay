# 安装、切换与故障恢复

[返回中文首页](../README.zh-CN.md) · [English](usage.md)

## 安装前检查

在 Windows 的本地磁盘上选择可信目录，使用 Git 克隆项目。登录启动项会从该路径执行脚本，安装时会以指定 Linux 发行版的 root 身份运行映射脚本。请先审查项目和更新，避免使用其他人可写的共享目录。

在 Windows PowerShell 中运行下列命令。将 `Ubuntu` 换成实际发行版名称。

```powershell
wsl --list --verbose
wsl -d Ubuntu -- wslinfo --networking-mode
wsl -d Ubuntu -- systemctl is-system-running
wsl -d Ubuntu -- /usr/bin/python3 --version
node --version
Get-NetTCPConnection -LocalPort 443 -State Listen -ErrorAction SilentlyContinue
```

需要 WSL 2、镜像网络、systemd、Linux 中的 Python 3.10+ 和 Windows 上的 Node.js 22+。如果 `127.0.0.1:443` 或通配地址已被占用，请先确认占用程序。安装器不会结束其他程序。

如需启用镜像网络，将下方配置合并到 `%UserProfile%\.wslconfig`，已有的 `[wsl2]` 段不要重复创建。修改会影响其他 WSL 2 发行版，保存所有工作后再按微软说明重启 WSL。参阅[镜像网络](https://learn.microsoft.com/zh-cn/windows/wsl/networking#mirrored-mode-networking)和 [systemd](https://learn.microsoft.com/zh-cn/windows/wsl/systemd)。

```ini
[wsl2]
networkingMode=mirrored
```

## 试用与配置

在仓库根目录运行 `node tools/smoke.cjs Ubuntu`。它使用临时端口和两个公开默认域名，不加载本地配置，不写入系统。请确认所在网络允许转发。

默认配置只包含两个 OpenAI 域名。要自定义列表，可以在未启用时执行以下命令。已有本地配置时直接编辑即可。

```powershell
Copy-Item -LiteralPath .\config.example.json -Destination .\config.local.json
```

本地配置完整替代默认列表。使用 1 至 32 个互不重复的小写 ASCII 域名，至少两段。不得使用 IP、通配符、URL、路径或端口。仅添加可信且获准访问的服务。本地文件已被 Git 忽略。

## 操作顺序

在仓库根目录按需运行下列命令。

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Validate
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Enable -Distro Ubuntu
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Status
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Check
```

`Status` 查看本地状态。`Check` 按配置顺序逐一验证解析、TLS 证书和域名，不发送凭据或模型请求。再回到 WSL 项目中发一条简短消息验证对话。脚本的 RemoteSigned 策略只在当前 PowerShell 进程中生效，仍受组织策略约束。

工具一次管理一个发行版。首次启用时可指定 `-Distro`，之后使用已记录的名称。切换域名、更新、移动目录、切换发行版或删除工具前，请先双击 `disable.cmd` 或执行以下命令。

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Disable
```

## 系统变更与恢复

| 位置 | 用途 |
| --- | --- |
| Windows `127.0.0.1:443` | 本机 Node.js 进程 |
| `%LOCALAPPDATA%\CodexWslRelay\install.json` | 路径、发行版与域名列表 |
| `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\CodexWslRelay` | 当前用户登录启动 |
| `/etc/systemd/system/codex-wsl-relay.service` | WSL 启动时恢复域名映射 |
| `/usr/local/lib/codex-wsl-relay.py` | Linux 本地映射脚本副本 |
| `/etc/hosts` | 带 `# codex-wsl-relay:v1` 标记的记录 |

同一发行版中使用系统解析的应用都会受到影响。工具不修改 Windows hosts、DNS、证书、防火墙、WSL 网络模式或 Codex 账号。它只支持带可见 SNI 的 TCP/TLS，不处理 QUIC、明文 HTTP 或通用代理请求。

- **旧版迁移**。先从原安装目录停用旧版，在新目录中设置本地配置，再启用。不要将备份、日志或私有配置复制进公开提交。
- **端口冲突或已有映射**。核对占用者与原有 hosts 内容，保留无关记录。
- **重启后无法连接**。检查 Windows 用户 PATH 中的 Node.js 和仓库位置。转发进程异常退出后不会自动重启，可以再次运行 Enable。
- **证书错误**。检查系统时间和受信任证书链。请保留证书校验。
- **检查通过但无法对话**。核对账号、模型权限、服务状态和实际需要的其他域名。独立 DNS、外部代理或隐藏 SNI 可能使映射不生效。
- **撤销中断**。恢复原仓库路径和发行版后重复执行 Disable。如果发行版已被删除，请根据上表核对归属后处理遗留项。保留其他应用的记录和已有的 `.wslconfig`。
