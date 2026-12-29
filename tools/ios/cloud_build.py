"""Local controller for the owner-only GitHub Actions program build."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

from check_build_inputs import ROOT
from build_inputs import pack

BASE = ROOT / "out/ios-private"
BRANCH = "dev/ios-asia"


def gh(*args, data=None):
    # No passphrase, signed URL or authentication token in command arguments.
    proc = subprocess.run(["gh", *args], cwd=ROOT, input=data, stdout=subprocess.PIPE, check=True)
    return proc.stdout.decode("utf-8").strip()


def crypt(work, source, output, decrypt=False):
    gpg = shutil.which("gpg") or "C:/Program Files/Git/usr/bin/gpg.exe"
    (work / "gnupg").mkdir(mode=0o700, exist_ok=True)
    mode = ["--decrypt"] if decrypt else ["--cipher-algo", "AES256", "--compress-algo",
                                          "none", "--symmetric"]
    subprocess.run([gpg, "--homedir", "gnupg", "--batch", "--no-symkey-cache",
                    "--pinentry-mode", "loopback", "--passphrase-fd", "0",
                    "--output", output, *mode, source], cwd=work, check=True,
                   input=(work / "passphrase").read_bytes() + b"\n")


def prepare(work):
    work.mkdir(mode=0o700, parents=True)
    pack(work / "inputs.zip")
    with (work / "passphrase").open("xb") as f:
        f.write(secrets.token_hex(32).encode("ascii"))
    crypt(work, "inputs.zip", "inputs.gpg")
    print(f"已在本机加密 {work.name}/inputs.gpg，未连接 GitHub。")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def temporary_url(repo, asset):
    # Request the short-lived handoff locally. Never forward an owner credential to
    # the runner or to the storage host that GitHub redirects the client to.
    request = Request(f"https://api.github.com/repos/{repo}/releases/assets/{int(asset)}",
                      headers={"Accept": "application/octet-stream",
                               "Authorization": "Bearer " + gh("auth", "token", "-h", "github.com")})
    try:
        with build_opener(NoRedirect()).open(request, timeout=30):
            pass
    except HTTPError as exc:
        url = exc.headers.get("Location", "")
        if exc.code == 302 and url.startswith("https://release-assets.githubusercontent.com/"):
            return url.encode("ascii")
    raise ValueError("GitHub 没有返回临时下载地址")


def start(work, repo):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII):
        raise ValueError("需要明确指定 GitHub 仓库 owner/repository")
    base = f"repos/{repo}"
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if gh("api", f"{base}/branches/{BRANCH}", "--jq", ".commit.sha") != head:
        raise ValueError("本地版本与远端开发分支不一致")
    if gh("api", "user", "--jq", ".login").lower() != repo.split("/")[0].lower():
        raise ValueError("只能在自己的仓库启动")
    names = gh("secret", "list", "-R", repo, "--json", "name", "--jq", ".[].name").splitlines()
    if {"REBLUE_INPUT_URL", "REBLUE_BUILD_KEY"}.intersection(names) or (work / "job.json").exists():
        raise ValueError("已有待处理的任务或同名密钥，请先核对")
    source = work / "inputs.gpg"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    tag = "ios-transfer-" + secrets.token_hex(10)
    release = json.loads(gh("api", base + "/releases", "-f", "tag_name=" + tag,
                            "-f", "target_commitish=" + head, "-F", "draft=true"))
    if not release["draft"]:
        raise ValueError("没有创建草稿，停止上传")
    job = {"repo": repo, "draft": release["id"], "tag": tag, "sha": head}
    record = work / "job.json"
    record.write_text(json.dumps(job))
    added = []
    try:
        gh("release", "upload", tag, str(source), "-R", repo)
        assets = json.loads(gh("api", f"{base}/releases/{release['id']}/assets"))
        if len(assets) != 1 or assets[0]["name"] != source.name:
            raise ValueError("临时附件核对失败")
        for name, value in (("REBLUE_INPUT_URL", temporary_url(repo, assets[0]["id"])),
                            ("REBLUE_BUILD_KEY", (work / "passphrase").read_bytes())):
            gh("secret", "set", name, "-R", repo, data=value)
            added.append(name)
        url = gh("workflow", "run", "ios-platform.yml", "--ref", BRANCH, "-R", repo,
                 "-f", "input_sha256=" + digest)
        print(url)
        job["run"] = int(url.rsplit("/", 1)[-1])
        record.write_text(json.dumps(job))
    finally:
        # GitHub snapshots repository secrets when a run is queued.
        failures = []
        for name in added:
            try:
                gh("secret", "delete", name, "-R", repo)
            except subprocess.CalledProcessError:
                failures.append(name)
        if "run" not in job:
            remove_draft(work, job)
        if failures:
            raise ValueError("请清理本次未能移除的密钥：" + ", ".join(failures))


def remove_draft(work, job):
    if job.get("removed"):
        return
    draft = f"repos/{job['repo']}/releases/{int(job['draft'])}"
    release = json.loads(gh("api", draft))
    if (not release["draft"] or release["tag_name"] != job["tag"] or
            not re.fullmatch(r"ios-transfer-[0-9a-f]{20}", job["tag"])):
        raise ValueError("临时草稿不匹配，未清理")
    gh("api", "-X", "DELETE", draft)
    job["removed"] = True
    (work / "job.json").write_text(json.dumps(job))


def finish(work):
    job = json.loads((work / "job.json").read_text())
    repo = job["repo"]
    run = str(int(job["run"]))
    status = json.loads(gh("run", "view", run, "-R", repo, "--json", "headSha,status,conclusion"))
    if status["status"] != "completed" or status["headSha"] != job["sha"]:
        raise ValueError("任务未结束或版本不符")
    remove_draft(work, job)
    gh("run", "download", run, "-R", repo, "--name", "ios-result", "--dir", str(work))
    success = status["conclusion"] == "success"
    output = "program.zip" if success else "build.log"
    crypt(work, "result.gpg", output, decrypt=True)
    if success:
        from package_ipa import check_program
        with zipfile.ZipFile(work / output) as program:
            check_program(program)
    print(work / output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="手动交接加密的 iPhone 编译输入和结果。")
    cli.add_argument("command", choices=("prepare", "start", "finish"))
    cli.add_argument("session", help="out/ios-private 下的独立目录名")
    cli.add_argument("--repo", help="仅 start 需要，例如 owner/repository")
    args = cli.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.session):
        cli.error("请使用字母、数字、下划线和短横线")
    folder = BASE / args.session
    try:
        if args.command == "prepare":
            prepare(folder)
        elif args.command == "start":
            if not args.repo:
                cli.error("请用 --repo 指定目标仓库")
            start(folder, args.repo)
        else:
            finish(folder)
    except (OSError, subprocess.CalledProcessError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(f"交接失败：{exc}")
