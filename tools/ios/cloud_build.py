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
import time
import zipfile

from check_build_inputs import ROOT
from build_inputs import pack

BASE = ROOT / "out/ios-private"
BRANCH = "dev/ios-asia"


def gh(*args, data=None):
    # GitHub CLI owns authentication. Pass the build key only on stdin.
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


def wait_for_handoff(job, timeout=90):
    # Dispatch can return before GitHub has propagated the secret to the run.
    deadline = time.monotonic() + timeout
    route = f"repos/{job['repo']}/actions/runs/{job['run']}"
    while time.monotonic() < deadline:
        jobs = json.loads(gh("api", route + "/jobs"))["jobs"]
        for task in jobs:
            if task["name"] == "draft" and task["status"] == "completed":
                if task["conclusion"] != "success":
                    raise ValueError("附件授权失败，请用 finish 清理本次草稿")
                return
        time.sleep(3)
    raise ValueError("等待授权超时，临时口令将移除。请在任务结束后运行 finish")


def start(work, repo, probe=False):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII):
        raise ValueError("需要明确指定 GitHub 仓库 owner/repository")
    base = f"repos/{repo}"
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if gh("api", f"{base}/branches/{BRANCH}", "--jq", ".commit.sha") != head:
        raise ValueError("本地版本与远端开发分支不一致")
    if gh("api", "user", "--jq", ".login").lower() != repo.split("/")[0].lower():
        raise ValueError("只能在自己的仓库启动")
    names = gh("secret", "list", "-R", repo, "--json", "name", "--jq", ".[].name").splitlines()
    if "REBLUE_BUILD_KEY" in names or (work / "job.json").exists():
        raise ValueError("已有待处理的任务或同名密钥，请先核对")
    if probe:
        work.mkdir(mode=0o700, parents=True)
        source = work / "build.sh"
        source.write_bytes(subprocess.check_output(
            ["git", "show", "HEAD:tests/ios-link/build.sh"], cwd=ROOT))
        key = secrets.token_hex(32).encode("ascii")
        digest = ""
    else:
        source = work / "inputs.gpg"
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        key = (work / "passphrase").read_bytes()
        if not re.fullmatch(rb"[0-9a-f]{64}", key):
            raise ValueError("构建口令格式不符")
    tag = "ios-transfer-" + secrets.token_hex(10)
    release = json.loads(gh("api", base + "/releases", "-f", "tag_name=" + tag,
                            "-f", "target_commitish=" + head, "-F", "draft=true"))
    if not release["draft"]:
        raise ValueError("没有创建草稿，停止上传")
    job = {"repo": repo, "draft": release["id"], "tag": tag, "sha": head, "probe": probe}
    record = work / "job.json"
    record.write_text(json.dumps(job))
    added = False
    try:
        gh("release", "upload", tag, str(source), "-R", repo)
        assets = json.loads(gh("api", f"{base}/releases/{release['id']}/assets"))
        if len(assets) != 1 or assets[0]["name"] != source.name:
            raise ValueError("临时附件核对失败")
        gh("secret", "set", "REBLUE_BUILD_KEY", "-R", repo, data=key)
        added = True
        if gh("api", base + "/actions/secrets/REBLUE_BUILD_KEY", "--jq", ".name") != "REBLUE_BUILD_KEY":
            raise ValueError("GitHub 尚未就绪，请检查临时密钥")
        url = gh("workflow", "run", "ios-platform.yml", "--ref", BRANCH, "-R", repo,
                 "-f", "input_sha256=" + digest, "-f", f"asset_id={assets[0]['id']}")
        print(url, flush=True)
        job["run"] = int(url.rsplit("/", 1)[-1])
        record.write_text(json.dumps(job))
        wait_for_handoff(job)
    finally:
        try:
            if added:
                gh("secret", "delete", "REBLUE_BUILD_KEY", "-R", repo)
        finally:
            if "run" not in job:
                remove_draft(work, job)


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
    status = json.loads(gh("run", "view", run, "-R", repo, "--json", "headSha,status,conclusion,jobs"))
    if status["status"] != "completed" or status["headSha"] != job["sha"]:
        raise ValueError("任务未结束或版本不符")
    remove_draft(work, job)
    if job.get("probe"):
        if status["conclusion"] != "success":
            raise ValueError("附件预检未通过，已清理草稿")
        print("公开样本下载比对通过，已清理草稿。")
        return
    success = status["conclusion"] == "success"
    if not success:
        device = next((task for task in status["jobs"] if task["name"] == "iphoneos"), None)
        if device is not None and not device.get("steps"):
            raise ValueError("iPhone 构建未执行任何步骤，已清理草稿。请查看任务的机器分配或授权提示")
    gh("run", "download", run, "-R", repo, "--name", "ios-result", "--dir", str(work))
    output = "program.zip" if success else "build.log"
    crypt(work, "result.gpg", output, decrypt=True)
    if success:
        from package_ipa import check_program
        with zipfile.ZipFile(work / output) as program:
            check_program(program)
    print(work / output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="手动交接加密的 iPhone 编译输入和结果。")
    cli.add_argument("command", choices=("prepare", "probe", "start", "finish"))
    cli.add_argument("session", help="out/ios-private 下的独立目录名")
    cli.add_argument("--repo", help="probe 和 start 需要，例如 owner/repository")
    args = cli.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.session):
        cli.error("请使用字母、数字、下划线和短横线")
    folder = BASE / args.session
    try:
        if args.command == "prepare":
            prepare(folder)
        elif args.command in ("probe", "start"):
            if not args.repo:
                cli.error("请用 --repo 指定目标仓库")
            start(folder, args.repo, probe=args.command == "probe")
        else:
            finish(folder)
    except (OSError, subprocess.CalledProcessError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(f"交接失败：{exc}")
