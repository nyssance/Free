from pathlib import Path
from platform import system
from typing import Final, Literal
lazy import locale
lazy from shutil import which

from fabric import task
lazy import rich
lazy from fabric.util import get_local_user
lazy from InquirerPy import inquirer
lazy from InquirerPy.base.control import Choice
lazy from InquirerPy.separator import Separator
lazy from invoke import Context

VERSION: Final = "0.64"
PM: Literal["brew", "scoop"] = "scoop" if system() == "Windows" else "brew"


def check() -> None:
    if Path.cwd() != Path.home():
        msg = "Please `cd ~`."
        raise OSError(msg)


check()


# ruff:file-ignore[docstring-summary-without-period, docstring-summary-without-terminal-punctuation]
@task(default=True)
def hello(c: Context) -> None:
    """Hello"""
    rich.print(f"Hello ~ {get_local_user()}")
    rich.print(f"Version: {VERSION}")
    fabric_python = Path(
        "~/AppData/Roaming/uv/tools/fabric/Scripts/python.exe"
        if system() == "Windows"
        else "~/.local/share/uv/tools/fabric/bin/python"
    ).expanduser()
    rich.print(f"Interpreter: {fabric_python}")
    rich.print("fab task -h 可以查看 task\n")
    c.run("fab -l", echo=False)
    c.run("git --no-pager config --global --list")
    if system() == "Windows":
        rich.print("Suggestion: `git config --global core.autocrlf input`")


@task
def profile(c: Context) -> None:
    """配置"""
    match system():
        case "Darwin":
            c.run("open ~/.zshrc")
        case "Windows":
            c.run("notepad $PROFILE")


@task
def beautify(c: Context) -> None:
    """美化"""
    hint("install starship")
    c.run(f"{PM} install starship")
    hint(f"install {gettext("fonts")}: Cascadia Code NF, JetBrainsMono Nerd Font")
    match PM:
        case "brew":
            c.run(f"{PM} install font-cascadia-code-nf font-jetbrains-mono-nerd-font")
        case "scoop":
            c.run(f"{PM} bucket add nerd-fonts")
            c.run(f"{PM} install CascadiaCode-NF")
    cleanup(c)


@task(aliases=["clean"])
def cleanup(c: Context) -> None:
    """清理"""
    match PM:
        case "brew":
            hint("clean Homebrew")
            c.run(f"{PM} cleanup")
            c.run(f"{PM} vulns", warn=True)
            c.run(f"{PM} doctor", warn=True)
        case "scoop":
            hint("clean Scoop")
            c.run(f"{PM} cleanup --all")
            c.run(f"{PM} checkup")
    hint("clean uv")
    c.run("uv cache prune")


@task
def install(c: Context) -> None:  # ruff:ignore[complex-structure]
    """安装"""
    roles = inquirer.checkbox(
        gettext("install"),
        [
            Separator(),
            Choice("android", "Android"),
            *([Choice("ios", "iOS / macOS")] if system() == "Darwin" else []),
            Choice("js", "JavaScript & TypeScript"),
            Choice("python", "Python"),
            Choice("rust", "Rust"),
            Separator("-- Database ---"),
            Choice("mysql", "MySQL"),
            Choice("redis", "Redis"),
            Separator("-- Others -----"),
            "fastlane",
            "zoxide",
            Separator()
        ],
        transformer=lambda result: ", ".join(result) if len(result) > 0 else "",
        instruction="(Space for select)"
    ).execute()
    if not roles:
        return
    if "android" in roles:
        hint("install ktlint")
        c.run(f"{PM} install ktlint")
    if "ios" in roles:
        hint("install XcodeGen, Baguette, SwiftLint")
        c.run("brew install xcodegen baguette swiftlint")
    if "js" in roles:
        hint("install Bun")
        c.run(f"{PM} install bun")
    if "python" in roles:
        hint("install Ruff, ty")
        c.run("uv tool install ruff")
        c.run("uv tool install ty")
    if "rust" in roles:
        hint("install Rust")
        if system() == "Windows":
            c.run("start https://www.rust-lang.org/learn/get-started")
        else:
            c.run(
                "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs"
                " | sh -s -- -y --component rust-analyzer,rust-src"
            )
    # 数据库
    if "mysql" in roles:
        hint("install MySQL")
        c.run(f"{PM} install mysql")
    if "redis" in roles:
        hint("install Redis")
        c.run(f"{PM} install redis")
    # 其他
    if "fastlane" in roles:
        hint("install fastlane")
        c.run(f"{PM} install fastlane")
    if "zoxide" in roles:
        hint("install zoxide fzf")
        c.run(f"{PM} install zoxide fzf")
    cleanup(c)


@task
def remove(c: Context) -> None:
    """删除"""
    # if not c.config.sudo.password:
    #     uv_run("fab remove --prompt-for-sudo-password", echo=False)
    #     return


@task(aliases=["u"], help={"config": "选择更新配置文件 (.fabric.yaml / .zshrc)"})
def upgrade(c: Context, *, config: bool = False) -> None:
    """升级"""
    hint(f"upgrade 自己 当前版本 {VERSION} 变化在下次执行时生效")
    remote = "https://raw.githubusercontent.com/nyssance/Free/main/"
    download(c, f"{remote}fabfile.py")
    if config:
        selected = inquirer.checkbox(
            gettext("configure"),
            [Separator(), Choice(".fabric.yaml", enabled=True), Choice(".zshrc"), Separator()],
            instruction="(Space for select)"
        ).execute()
        if ".fabric.yaml" in selected:
            download(c, f"{remote}fabric.{"windows." if system() == "Windows" else ""}yaml", ".fabric.yaml")
        if ".zshrc" in selected:
            download(c, f"{remote}zshrc", ".zshrc")
            c.run("zsh -lc 'source .zshrc'")
    match PM:
        case "brew":
            hint("upgrade Homebrew")
            c.run(f"{PM} update")
            # --greedy: 自动更新(auto_updates,如 Flutter)与 version :latest 的 cask 默认会被跳过;brew 装的由 brew 升
            c.run(f"{PM} upgrade --greedy")
        case "scoop":
            hint("upgrade Scoop")
            c.run(f"{PM} update --all")
    if which("android"):
        hint("upgrade Android SDK")
        c.run("android sdk update")
    hint("upgrade uv/python/tool")
    c.run("uv self update")
    c.run("uv python upgrade")
    c.run("uv tool upgrade --all")
    hint("upgrade Rust")
    c.run("rustup update")
    cleanup(c)
    hint(f"upgrade {gettext("completed")}")


@task
def winget(c: Context) -> None:
    """升级 winget 软件"""
    command = inquirer.select(
        "winget", [Choice("winget upgrade", gettext("list")), Choice("winget upgrade --all", gettext("upgrade all"))]
    ).execute()
    hint("upgrade winget")
    c.run(command)


def download(c: Context, url: str, name: str | None = None) -> None:
    command = f"{url} > {name}" if name else f"-O {url}"
    c.run(f"curl -fsSL {command}")


def gettext(message: str) -> str:
    chinese = ("Chinese (Simplified)_China" if system() == "Windows" else "zh_CN") in locale.getlocale()
    return ZH_CN[message] if chinese else message.capitalize()


def hint(value: str) -> None:
    color_map = {"clean": "yellow", "configure": "cyan", "install": "green", "remove": "red", "upgrade": "blue"}
    operation, message = value.split(" ", 1)
    rich.print(f"[on {color_map.get(operation, "white")}]{gettext(operation)}", message)


ZH_CN = {
    "beautify": "美化",
    "clean": "清理",
    "configure": "配置",
    "install": "安装",
    "remove": "移除",
    "upgrade": "升级",
    "cancel": "取消",
    "completed": "完成",
    "fonts": "字体",
    "list": "查看",
    "upgrade all": "全部升级"
}
