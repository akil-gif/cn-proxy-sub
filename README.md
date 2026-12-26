# cn-proxy-sub

自动生成的中国大陆出口（CN）免费代理 Clash / Mihomo 订阅。

## 订阅地址

- **订阅地址（推荐，实时跟随 GitHub，无 CDN 缓存）**：
  `https://gh-proxy.com/https://raw.githubusercontent.com/akil-gif/cn-proxy-sub/main/clash.yaml`
- 备用（同样实时）：
  `https://ghproxy.net/https://raw.githubusercontent.com/akil-gif/cn-proxy-sub/main/clash.yaml`
- 备用（jsDelivr，可能有缓存延迟）：
  `https://cdn.jsdelivr.net/gh/akil-gif/cn-proxy-sub@main/clash.yaml`
- GitHub Raw（需能直连 GitHub）：
  `https://raw.githubusercontent.com/akil-gif/cn-proxy-sub/main/clash.yaml`

## 工作原理

- `gen_clash.py`：抓取 proxy.scdn.io（CN HTTP/SOCKS5）、proxifly CN 列表、89IP 等公开免费代理源，逐条实测 HTTP GET + HTTPS CONNECT（校验证书），只保留回显归属地为「中国」且两项都通过的节点，输出 `clash.yaml`。
- `.github/workflows/update.yml`：GitHub Actions 每 15 分钟自动运行，提交到 GitHub 并强制同步到 Gitee 仓库 `yun-stole-my-drink/cn-proxy-sub`（通过账号 SSH 公钥，Actions secret `GITEE_SSH_KEY`）。

## Clash Verge 使用

1. 订阅 → 新建 → 类型选「远程」
2. 订阅链接粘贴 Gitee 地址 → 保存
3. **不要开「全局模式」或「虚拟网卡模式(TUN)」**：这类免费代理只适合单个程序临时用。保持「规则」模式，在「代理」页把 `CN-SELECT` 设为 `DIRECT` 时正常上网；需要用时再临时选 `CN-xxx` 节点，用完切回 `DIRECT`。

## 注意

- 免费公共代理存活时间很短，节点列表每次刷新都会大幅变化。
- 仅用于访问无需登录的公开页面或测试；**不要**通过免费代理登录账号、支付或传输敏感信息；如遇证书不受信任提示请立即停用。
- 仅限合法合规用途。
