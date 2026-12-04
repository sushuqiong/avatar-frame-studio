#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把一个本地目录发布成 GitHub 公开仓库，并启用 GitHub Pages。

为什么不用 git push / MCP 连接器：
- 本机的 GitHub App 安装令牌只有「读」权限，所有写操作返回
  `403 Resource not accessible by integration`（create_repository / push_files /
  create_or_update_file 全部如此），换仓库、换会话、重连都无效。
- 因此改用**用户自己的 classic PAT** 走 REST Git Data API：
  POST /git/blobs -> POST /git/trees -> POST /git/commits -> POST|PATCH /git/refs。
  效果等同一次 git push，历史里只有一条干净提交，且不需要本地 git 仓库。

令牌来源（任选其一，脚本不会打印令牌值）：
  1. 环境变量 GITHUB_TOKEN
  2. ~/.gh_token.txt（支持 # 注释行，取最后一行非空内容）

用法：
  python publish_github.py --dir <待发布目录> [--owner sushuqiong]
      [--repo avatar-frame-studio] [--branch main] [--pages-path /docs]

PAT 权限建议：classic PAT 勾 repo（含创建仓库与 Pages 权限）。
若只想用最小权限 public_repo，请先在 GitHub 网页手动建好空公开仓库，
并把 Pages 手动设为 main / docs；脚本会自动检测仓库已存在并跳过创建。
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode", "node_modules"}
SKIP_SUFFIX = {".pyc", ".pyo", ".DS_Store"}


def get_token():
    t = os.environ.get("GITHUB_TOKEN", "").strip()
    if t:
        return t
    p = Path.home() / ".gh_token.txt"
    if p.is_file():
        lines = [l.strip() for l in p.read_text(encoding="utf-8").splitlines()]
        lines = [l for l in lines if l and not l.startswith("#")]
        if lines:
            return lines[-1]
    return ""


def req(method, path, token, body=None, timeout=120):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Authorization", "Bearer " + token)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    r.add_header("User-Agent", "avatar-frame-studio-publisher")
    if data:
        r.add_header("Content-Type", "application/json")
    # 本机 127.0.0.1 / 系统代理会拦截直连，显式走空代理
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with op.open(r, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return (resp.status, json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        return (e.code, {"_error": detail[:800]})
    except Exception as e:
        return (-1, {"_error": repr(e)})


def collect(root: Path):
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.suffix in SKIP_SUFFIX or p.name in SKIP_SUFFIX:
            continue
        files.append((rel.as_posix(), p))
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--owner", default="sushuqiong")
    ap.add_argument("--repo", default="avatar-frame-studio")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--pages-path", default="/docs")
    ap.add_argument("--resume-first", type=int, default=0,
                    help="复用日志中已成功上传的前 N 个 blobs，避免超时后整批重传")
    a = ap.parse_args()

    root = Path(a.dir).resolve()
    token = get_token()
    if not token:
        print("未找到令牌：设置 GITHUB_TOKEN，或写入 ~/.gh_token.txt（一行）")
        return 1
    print("令牌：已读取（长度 %d，不打印内容）" % len(token))

    files = collect(root)
    total_mb = sum(p.stat().st_size for _, p in files) / 1024 / 1024
    print("待发布：%d 个文件，%.2f MB，来源 %s" % (len(files), total_mb, root))

    # 1) 身份
    code, me = req("GET", "/user", token)
    if code != 200:
        print("!! 令牌无效或非用户令牌：HTTP %s %s" % (code, me.get("_error", me)))
        return 2
    print("身份：%s" % me.get("login"))

    owner_repo = "%s/%s" % (a.owner, a.repo)

    # 2) 仓库：不存在则创建（Public）
    code, repo = req("GET", "/repos/" + owner_repo, token)
    if code == 200:
        print("仓库已存在：%s (private=%s)" % (repo.get("full_name"), repo.get("private")))
    elif code == 404:
        code, repo = req("POST", "/user/repos", token, {
            "name": a.repo,
            "description": "微信方形透明头像框的可复现设计方法、Skill 与 100 + 24 款低重复成品",
            "private": False,
            "autoInit": True,
            "hasIssues": True,
            "hasWiki": False,
            "hasProjects": False,
        })
        if code not in (201, 200):
            print("!! 创建仓库失败 HTTP %s：%s" % (code, repo.get("_error", repo)))
            print("   可能原因：PAT 只有 public_repo 权限（不含建仓/ Pages 写权限）。")
            print("   解法：给 PAT 加 repo 权限，或先在 GitHub 网页建好空公开仓库再重跑。")
            return 3
        print("已创建 Public 仓库：%s" % repo.get("full_name"))
        time.sleep(2)
    else:
        print("!! 查询仓库失败 HTTP %s：%s" % (code, repo.get("_error", repo)))
        return 3

    # 3) 现有 HEAD（若有）
    code, ref = req("GET", "/repos/%s/git/ref/heads/%s" % (owner_repo, a.branch), token)
    parents, base_tree = [], None
    if code == 200:
        head = ref["object"]["sha"]
        c2, commit = req("GET", "/repos/%s/git/commits/%s" % (owner_repo, head), token)
        if c2 == 200:
            parents, base_tree = [head], commit["tree"]["sha"]
        print("现有 HEAD：%s" % head[:12])
    else:
        print("空仓库，将创建首个提交")

    # 3.5) 空仓库不能直接用 Git Data API：POST /git/blobs 会返回
    #      409 "Git Repository is empty"。先用 Contents API 建首个提交，
    #      种子文件选 README.md，随后 tree 会用正式 README.md 覆盖它，不留多余文件。
    if not parents:
        print("空仓库：先用 Contents API 初始化，避免 /git/blobs 返回 409")
        seed = "# avatar-frame-studio\n"
        code, init = req("PUT", "/repos/%s/contents/README.md" % owner_repo, token, {
            "message": "Initialize repository",
            "content": base64.b64encode(seed.encode("utf-8")).decode("ascii"),
        })
        if code not in (201, 200):
            print("!! 初始化失败 HTTP %s：%s" % (code, init.get("_error", init)))
            return 3
        time.sleep(1)
        branches = [a.branch]
        c0, meta = req("GET", "/repos/" + owner_repo, token)
        if c0 == 200 and meta.get("default_branch") not in branches:
            branches.append(meta["default_branch"])
        for br in branches:
            c1, rf = req("GET", "/repos/%s/git/ref/heads/%s" % (owner_repo, br), token)
            if c1 != 200:
                continue
            hd = rf["object"]["sha"]
            c2, cm = req("GET", "/repos/%s/git/commits/%s" % (owner_repo, hd), token)
            if c2 == 200:
                parents, base_tree = [hd], cm["tree"]["sha"]
                print("初始化后 HEAD：%s (%s)" % (hd[:12], br))
                break
        if not parents:
            print("!! 初始化后仍读不到 HEAD，请检查仓库默认分支")
            return 3

    # 4) 上传 blobs；断点续传只复用日志中明确成功的连续前缀
    print("\n>>> 上传 %d 个 blobs" % len(files))
    items = []
    resume_first = max(0, min(a.resume_first, len(files)))
    if resume_first:
        print("复用前 %d 个已成功上传的 blobs" % resume_first)
    for i, (rel, p) in enumerate(files, 1):
        raw = p.read_bytes()
        expected = hashlib.sha1(
            ("blob %d\0" % len(raw)).encode("ascii") + raw
        ).hexdigest()
        if i <= resume_first:
            sha = expected
        else:
            payload = {
                "content": base64.b64encode(raw).decode("ascii"),
                "encoding": "base64",
            }
            for attempt in range(3):
                code, b = req("POST", "/repos/%s/git/blobs" % owner_repo,
                              token, payload, timeout=180)
                if code in (201, 200):
                    break
                if code != -1 or attempt == 2:
                    print("  !! %s HTTP %s %s" % (rel, code, b.get("_error", b)))
                    return 4
                print("  .. %s 网络超时，%d 秒后重试" % (rel, 3 * (attempt + 1)))
                time.sleep(3 * (attempt + 1))
            sha = b["sha"]
            if sha != expected:
                print("  !! %s 的远端 blob 哈希与本地不一致" % rel)
                return 4
        items.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})
        if i % 10 == 0 or i == len(files):
            print("  %d/%d" % (i, len(files)))

    # 5) tree
    tree_body = {"tree": items}
    if base_tree:
        tree_body["base_tree"] = base_tree
    code, tree = req("POST", "/repos/%s/git/trees" % owner_repo, token, tree_body)
    if code not in (201, 200):
        print("!! 组装 tree 失败 HTTP %s %s" % (code, tree.get("_error", tree)))
        return 5
    print("tree %s（%d 项）" % (tree["sha"][:12], tree.get("tree_count", len(items))))

    # 6) commit
    code, newc = req("POST", "/repos/%s/git/commits" % owner_repo, token, {
        "message": "Refine clean integrated square frame collections\n\n"
                   "- remove visible engineering labels, white cards and rectangular patches\n"
                   "- preserve all original Beijiang ornaments and transparent center contours\n"
                   "- update 100 + 24 frames, illustrated Word copy and GitHub Pages gallery",
        "tree": tree["sha"],
        "parents": parents,
    })
    if code not in (201, 200):
        print("!! 创建 commit 失败 HTTP %s %s" % (code, newc.get("_error", newc)))
        return 6
    print("commit %s" % newc["sha"][:12])

    # 7) ref
    if parents:
        code, r = req("PATCH", "/repos/%s/git/refs/heads/%s" % (owner_repo, a.branch),
                      token, {"sha": newc["sha"]})
    else:
        code, r = req("POST", "/repos/%s/git/refs" % owner_repo, token,
                      {"ref": "refs/heads/%s" % a.branch, "sha": newc["sha"]})
    if code not in (201, 200):
        print("!! 更新 ref 失败 HTTP %s %s" % (code, r.get("_error", r)))
        return 7
    print("ref heads/%s -> %s" % (a.branch, newc["sha"][:12]))

    # 8) 默认分支 + Public 兜底确认
    req("PATCH", "/repos/" + owner_repo, token,
        {"default_branch": a.branch, "private": False,
         "homepage": "https://%s.github.io/%s/" % (a.owner, a.repo)})
    code, repo = req("GET", "/repos/" + owner_repo, token)
    print("仓库状态：private=%s, default_branch=%s" %
          (repo.get("private"), repo.get("default_branch")))

    # 9) 启用 Pages
    pages_body = {"source": {"branch": a.branch, "path": a.pages_path}}
    code, pg = req("POST", "/repos/%s/pages" % owner_repo, token, pages_body)
    if code in (201, 200, 204):
        print("Pages 已启用：main %s" % a.pages_path)
    elif code == 409:
        code2, pg2 = req("PUT", "/repos/%s/pages" % owner_repo, token, pages_body)
        print("Pages 已更新：HTTP %s" % code2)
    else:
        print("!! Pages 自动启用失败 HTTP %s：%s" % (code, pg.get("_error", pg)))
        print("   请到仓库 Settings -> Pages，手动选 Source = %s / %s" %
              (a.branch, a.pages_path.lstrip("/")))

    # 10) 回读校验
    time.sleep(2)
    code, tr = req("GET", "/repos/%s/git/trees/%s?recursive=1" %
                   (owner_repo, a.branch), token)
    if code == 200:
        remote = {i["path"] for i in tr.get("tree", []) if i.get("type") == "blob"}
        local = {rel for rel, _ in files}
        missing = sorted(local - remote)
        extra = sorted(remote - local - {".gitignore"})
        print("\n回读：远端 %d 文件，本地 %d 文件；缺失 %d，多余 %d" %
              (len(remote), len(local), len(missing), len(extra)))
        if missing:
            print("  缺失示例：", missing[:8])
        ok = not missing
    else:
        ok, extra = False, []
        print("!! 回读失败 HTTP %s" % code)

    print("\n仓库地址： https://github.com/%s" % owner_repo)
    print("Pages 地址：https://%s.github.io/%s/" % (a.owner, a.repo))
    print("发布%s" % ("成功 ✓" if ok else "存在不一致，请检查"))
    return 0 if ok else 8


if __name__ == "__main__":
    sys.exit(main())
