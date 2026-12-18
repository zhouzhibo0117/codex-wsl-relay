# Codex WSL Relay

当 Windows 上的 Codex 能对话、WSL 2 里的同一服务却连接超时时，这个工具可以把指定域名的 HTTPS 连接交给 Windows 转发。

[English](README.md) · [详细使用说明](docs/usage.zh-CN.md) · [设计说明](docs/design.md) · [测试手册](docs/harness.md) · [安全说明](SECURITY.md) · [MIT 许可证](LICENSE)

```text
WSL 中的应用  ─── TLS ───► Windows 本机 127.0.0.1:443
                                     │
                            按 TLS 握手中的域名匹配
                                     │
                                     ▼
                              目标服务的 443 端口
```

应用仍然访问原域名并校验证书。工具读取 TLS 握手中的服务器名称，原样转发数据。无需安装第三方软件包、根证书或填写 API 密钥。

## 先判断是否适用

- Windows 也连不上时，先检查 Windows 的网络和服务状态。
- 仅 WSL 中个别域名超时，且 Windows 已获准访问这些服务时，可以试用。
- 如果 WSL 已能正常对话，通常无需安装。

## 先试用，再决定是否启用

需要 Windows 11、处于[镜像网络模式](https://learn.microsoft.com/zh-cn/windows/wsl/networking#mirrored-mode-networking)的 WSL 2、Windows 上的 Node.js 22 或更高版本，以及 Linux 中的 Python 3.10 或更高版本。请在 Windows PowerShell 中进入仓库目录，将 `Ubuntu` 换成实际发行版名称。

```powershell
wsl --list --verbose
node --version
node tools/smoke.cjs Ubuntu
```

测试只在本机临时端口运行，分别与两个默认域名进行 TLS 握手，不发送对话，也不写入系统配置。握手成功仍需在 Codex 中验证账号和对话。

## 正式启用

先阅读[系统变更和恢复方式](docs/usage.zh-CN.md)。请确认所在网络允许本机转发，WSL 中 systemd 已启用，Windows 本机 443 端口空闲。将仓库放在可信、路径固定的 Windows 本地磁盘目录。

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Enable -Distro Ubuntu
.\check.cmd
```

如果用的是默认发行版，可以双击 `enable.cmd`。检查通过后，回到 WSL 项目中发一条简短消息。移动或删除仓库前，请先双击 `disable.cmd`。

| 文件 | 用途 |
| --- | --- |
| `enable.cmd` | 启动本机转发、安装 WSL 映射服务、开启 Windows 登录启动 |
| `check.cmd` | 检查转发进程、登录启动项、映射、域名解析和证书 |
| `disable.cmd` | 移除受管映射和服务、取消登录启动并停止转发 |

## 添加其他域名

默认只处理 `chatgpt.com` 和 `api.openai.com`。如需添加其他获准访问的服务，先停用工具，把 `config.example.json` 复制为 `config.local.json`，编辑后重新启用。示例中的第三个域名仅用于演示。

```json
{
  "hosts": ["chatgpt.com", "api.openai.com", "service.example.org"]
}
```

映射影响所选发行版中访问这些域名的所有应用。请勿提交本地配置，也不要在公开问题中附上包含真实环境信息的日志。

本项目为独立社区工具，采用 [MIT 许可证](LICENSE)，与 OpenAI 和 Microsoft 无隶属关系。
