# -*- coding: utf-8 -*-
"""Fetch CN free-proxy sources, verify connectivity, render a Clash/Mihomo profile (clash.yaml).
Cross-platform: works on Windows (curl.exe) and Linux GitHub Actions runners (curl).
"""
import os, re, time, json, subprocess, urllib.request, concurrent.futures
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "clash.yaml")
LOG = os.path.join(BASE, "status.log")
CURL = "curl.exe" if os.name == "nt" else "curl"

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
CHECK_TARGET = "http://myip.ipip.net/"


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_retry(url, tries=3, delay=2, timeout=20):
    last = None
    for _ in range(tries):
        try:
            return fetch(url, timeout=timeout)
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def parse_hp(body, kind, tls=False):
    out = []
    for line in body.splitlines():
        m = re.match(r"^\s*(\d{1,3}(?:\.\d{1,3}){3}):(\d{2,5})\s*$", line)
        if m:
            out.append((kind, m.group(1), int(m.group(2)), tls))
    return out


def collect():
    cands = []
    notes = []

    for proto, kind, limit, tls in [("http", "http", 150, False), ("socks5", "socks5", 90, False), ("https", "http", 60, True)]:
        try:
            body = fetch_retry(f"https://proxy.scdn.io/text.php?protocol={proto}&country_code=CN")
            items = parse_hp(body, kind, tls)[:limit]
            cands += items
            notes.append(f"scdn {proto}: {len(items)}")
        except Exception as e:
            notes.append(f"scdn {proto} FAIL {e}")

    proxifly_urls = [
        "https://jsd.onmicrosoft.cn/gh/proxifly/free-proxy-list@main/proxies/countries/CN/data.txt",
        "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/countries/CN/data.txt",
        "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/countries/CN/data.txt",
    ]
    body = None
    for pu in proxifly_urls:
        try:
            body = fetch(pu)
            break
        except Exception:
            continue
    try:
        if body is None:
            raise RuntimeError("all proxifly mirrors failed")
        n = 0
        for line in body.splitlines():
            line = line.strip()
            m = re.match(r"^(socks5|socks4|https?|http)://(\d{1,3}(?:\.\d{1,3}){3}):(\d{2,5})/?$", line)
            if not m:
                continue
            scheme, ip, port = m.group(1), m.group(2), int(m.group(3))
            if scheme == "socks4":
                continue
            if scheme == "socks5":
                cands.append(("socks5", ip, port, False))
            elif scheme == "https":
                cands.append(("http", ip, port, True))
            else:
                cands.append(("http", ip, port, False))
            n += 1
            if n >= 320:
                break
        notes.append(f"proxifly: {n}")
    except Exception as e:
        notes.append(f"proxifly FAIL {e}")

    try:
        body = fetch_retry("https://www.89ip.cn/")
        pairs = re.findall(r"(\d{1,3}(?:\.\d{1,3}){3})\s*</td>\s*<td[^>]*>\s*(\d{2,5})\s*<", body)
        items = [("http", ip, int(port), False) for ip, port in pairs[:40]]
        cands += items
        notes.append(f"89ip: {len(items)}")
    except Exception as e:
        notes.append(f"89ip FAIL {e}")

    # 89ip pages 2-3
    for pg in (2, 3):
        try:
            body = fetch_retry(f"https://www.89ip.cn/index_{pg}.html", tries=2, delay=1)
            pairs = re.findall(r"(\d{1,3}(?:\.\d{1,3}){3})\s*</td>\s*<td[^>]*>\s*(\d{2,5})\s*<", body)
            items = [("http", ip, int(port), False) for ip, port in pairs[:40]]
            cands += items
            notes.append(f"89ip-p{pg}: {len(items)}")
        except Exception as e:
            notes.append(f"89ip-p{pg} FAIL {e}")

    # geonode CN API (pages 1-2)
    for pg in (1, 2):
        try:
            body = fetch_retry(f"https://proxylist.geonode.com/api/proxy-list?limit=100&page={pg}&sort_by=lastChecked&sort_type=desc&country=CN", tries=2, delay=1)
            j = json.loads(body)
            n = 0
            for it in j.get("data", []):
                ip = it.get("ip")
                try:
                    port = int(it.get("port", 0))
                except Exception:
                    continue
                protos = [str(x).lower() for x in (it.get("protocols") or [])]
                if not ip or not port:
                    continue
                if "socks5" in protos and "http" not in protos:
                    cands.append(("socks5", ip, port, False))
                else:
                    cands.append(("http", ip, port, ("https" in protos and "http" not in protos)))
                n += 1
            notes.append(f"geonode-p{pg}: {n}")
        except Exception as e:
            notes.append(f"geonode-p{pg} FAIL {e}")

    # proxy-list.download API
    for typ, kind in [("http", "http"), ("socks5", "socks5")]:
        try:
            body = fetch_retry(f"https://www.proxy-list.download/api/v1/get?type={typ}&country=CN", tries=2, delay=1)
            items = parse_hp(body, kind)[:60]
            cands += items
            notes.append(f"pld-{typ}: {len(items)}")
        except Exception as e:
            notes.append(f"pld-{typ} FAIL {e}")

    # proxyscrape API
    try:
        body = fetch_retry("https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&country=cn&proxy_format=ipport&format=text", tries=2, delay=1)
        items = parse_hp(body, "http")[:60]
        cands += items
        notes.append(f"proxyscrape: {len(items)}")
    except Exception as e:
        notes.append(f"proxyscrape FAIL {e}")

    seen = set()
    uniq = []
    for it in cands:
        key = (it[0], it[1], it[2])
        if key not in seen:
            seen.add(key)
            uniq.append(it)
    return uniq, notes


def check(item):
    kind, ip, port, tls = item
    scheme = "socks5h://" if kind == "socks5" else "http://"
    proxy = scheme + f"{ip}:{port}"
    try:
        r = subprocess.run(
            [CURL, "-sS", "--max-time", "6", "--proxy", proxy, CHECK_TARGET],
            capture_output=True, timeout=12,
        )
        out = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode == 0 and "当前 IP" in out:
            # also require a working HTTPS CONNECT tunnel with a valid certificate
            try:
                r2 = subprocess.run(
                    [CURL, "-sS", "--max-time", "8", "--proxy", proxy, "https://myip.ipip.net/"],
                    capture_output=True, timeout=14,
                )
            except Exception:
                return item, False, ""
            out2 = r2.stdout.decode("utf-8", "replace")
            if r2.returncode != 0 or "当前 IP" not in out2:
                return item, False, ""
            cn = "中国" in out
            loc = out.split("来自于：")[-1].strip().replace("\n", " ")[:40]
            return item, cn, loc
    except Exception:
        pass
    return item, False, ""


def render(proxies, generated_at):
    lines = [
        "# Clash / Mihomo profile generated by cn-sub gen_clash.py",
        f"# generated_at: {generated_at}",
        f"# nodes: {len(proxies)}  (verified: HTTP GET + HTTPS CONNECT with valid cert; still untrusted free proxies)",
        "proxies:",
    ]
    for name, kind, ip, port, tls in proxies:
        lines += [
            f"  - name: {name}",
            f"    type: {kind}",
            f"    server: {ip}",
            f"    port: {port}",
        ]
        if kind == "http" and tls:
            lines.append("    tls: true")
        if kind == "socks5":
            lines.append("    udp: false")
    names = [p[0] for p in proxies]
    lines += [
        "proxy-groups:",
        "  - name: CN-SELECT",
        "    type: select",
        "    proxies:",
        "      - DIRECT",
        "      - CN-AUTO",
    ]
    lines += [f"      - {n}" for n in names]
    lines += [
        "  - name: CN-AUTO",
        "    type: url-test",
        "    url: https://www.gstatic.com/generate_204",
        "    interval: 300",
        "    tolerance: 50",
        "    proxies:",
    ]
    lines += [f"      - {n}" for n in names] if names else ["      - DIRECT"]
    lines += [
        "rules:",
        "  - MATCH,CN-SELECT",
        "",
    ]
    return "\n".join(lines)


def run():
    t0 = time.time()
    cands, notes = collect()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=40) as ex:
        for item, cn, loc in ex.map(check, cands):
            if loc or cn:
                results.append((item, cn, loc))
    cn_ok = [r for r in results if r[1]]
    use = cn_ok if len(cn_ok) >= 8 else results
    use = use[:120]
    proxies = []
    for i, (item, cn, loc) in enumerate(use, 1):
        kind, ip, port, tls = item
        proxies.append((f"CN-{i:03d}", kind, ip, port, tls))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    yaml_text = render(proxies, now)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_text)
    os.replace(tmp, OUT)
    msg = [
        f"[{now}] candidates={len(cands)} reachable={len(results)} cn_confirmed={len(cn_ok)} exported={len(proxies)} elapsed={time.time()-t0:.1f}s",
        "  sources: " + "; ".join(notes),
    ]
    if proxies:
        msg.append("  first: " + ", ".join(f"{n}={k}:{ip}:{p}" for n, k, ip, p, t in proxies[:5]))
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("\n".join(msg) + "\n")
    print("\n".join(msg))
    return len(proxies)


if __name__ == "__main__":
    run()
