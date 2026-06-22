#!/usr/bin/env python3
"""照片管理工具 - RAW/JPG 整理与同步"""

import typer
from pathlib import Path
from typing import Optional

app = typer.Typer(
    help="照片管理工具 - RAW/JPG 整理与同步",
    invoke_without_command=True,
    no_args_is_help=True,
    add_completion=False,
    context_settings={"allow_interspersed_args": False},
)

# RAW 格式支持列表
RAW_EXTENSIONS = {
    '.nef', '.nrw',      # Nikon
    '.cr2', '.cr3',      # Canon
    '.arw', '.srf', '.sr2',  # Sony
    '.raf',              # Fuji
    '.rw2',              # Panasonic
    '.pef', '.dng',      # Pentax /通用
    '.orf',              # Olympus
    '.rwz',              # Panasonic (旧)
    '.3fr',              # Hasselblad
    '.fff',              # Hasselblad (旧)
    '.iiq',              # Phase One
    '.mrw',              # Minolta
    '.rwl',              # Leica
    '.kdc',              # Kodak
    '.dcr',              # Kodak (旧)
    '.erf',              # Epson
    '.raw',              # 通用 RAW 扩展名
}

# JPG 格式支持列表
JPG_EXTENSIONS = {'.jpg', '.jpeg', '.JPG', '.JPEG'}


def scan_photos(directory: Path) -> tuple[list[Path], list[Path]]:
    """扫描目录下的 RAW 和 JPG 文件"""
    raw_files = []
    jpg_files = []

    for item in directory.iterdir():
        if item.is_file() and not item.name.startswith('._'):
            ext = item.suffix.lower()
            if ext in RAW_EXTENSIONS:
                raw_files.append(item)
            elif ext in JPG_EXTENSIONS:
                jpg_files.append(item)

    return sorted(raw_files), sorted(jpg_files)


def organize_photos(directory: Path, interactive: bool = True):
    """整理照片到 RAW 和 JPG 文件夹"""
    raw_files, jpg_files = scan_photos(directory)

    if not raw_files and not jpg_files:
        typer.echo(f"在 {directory} 中未找到 RAW 或 JPG 文件")
        return

    # 显示待移动文件
    if raw_files:
        typer.echo(f"\nRAW 文件 ({len(raw_files)} 个):")
        for f in raw_files:
            typer.echo(f"  • {f.name}")

    if jpg_files:
        typer.echo(f"\nJPG 文件 ({len(jpg_files)} 个):")
        for f in jpg_files:
            typer.echo(f"  • {f.name}")

    if not interactive:
        typer.secho("\n✗ 模拟运行: 不会移动任何文件\n", fg=typer.colors.YELLOW)
        return

    typer.echo()
    confirm = typer.confirm("确认移动这些文件?")
    if not confirm:
        typer.echo("已取消")
        return

    # 创建目标文件夹
    raw_dir = directory / "RAW"
    jpg_dir = directory / "JPG"
    raw_dir.mkdir(exist_ok=True)
    jpg_dir.mkdir(exist_ok=True)

    # 移动文件
    for f in raw_files:
        f.rename(raw_dir / f.name)

    for f in jpg_files:
        f.rename(jpg_dir / f.name)

    typer.secho(f"\n✓ 完成!", fg=typer.colors.GREEN)
    typer.echo(f"  RAW: {len(raw_files)} 个 -> {raw_dir}")
    typer.echo(f"  JPG: {len(jpg_files)} 个 -> {jpg_dir}")


def sync_photos(directory: Path, interactive: bool = True, both: bool = False):
    """同步删除 - 检测并清理孤立文件（RAW 与 JPG 不匹配的）"""
    raw_dir = directory / "RAW"
    jpg_dir = directory / "JPG"

    if not raw_dir.exists():
        typer.echo(f"错误: RAW 文件夹不存在: {raw_dir}")
        return
    if not jpg_dir.exists():
        typer.echo(f"错误: JPG 文件夹不存在: {jpg_dir}")
        return

    # 获取文件名（不含扩展名）的集合
    raw_names = {f.stem for f in raw_dir.iterdir() if f.is_file() and not f.name.startswith('._')}
    jpg_names = {f.stem for f in jpg_dir.iterdir() if f.is_file() and not f.name.startswith('._')}

    # 找出 JPG 中有但 RAW 中没有的文件
    jpg_orphans = {f.stem: f for f in jpg_dir.iterdir() if f.is_file() and not f.name.startswith('._') and f.stem not in raw_names}
    # 找出 RAW 中有但 JPG 中没有的文件（仅在双向模式下）
    raw_orphans = {}
    if both:
        raw_orphans = {f.stem: f for f in raw_dir.iterdir() if f.is_file() and not f.name.startswith('._') and f.stem not in jpg_names}

    if not jpg_orphans and not raw_orphans:
        typer.echo("✓ 两边文件一致，无需同步")
        return

    # 显示待删除文件
    if jpg_orphans:
        typer.echo(f"\n发现 {len(jpg_orphans)} 个 JPG 文件在 RAW 中无对应:\n")
        for path in jpg_orphans.values():
            typer.echo(f"  • {path.name}")

    if raw_orphans:
        typer.echo(f"\n发现 {len(raw_orphans)} 个 RAW 文件在 JPG 中无对应:\n")
        for path in raw_orphans.values():
            typer.echo(f"  • {path.name}")

    if not interactive:
        typer.secho("\n✗ 模拟运行: 不会删除任何文件\n", fg=typer.colors.YELLOW)
        return

    typer.echo()
    confirm = typer.confirm("确认删除这些文件?")
    if not confirm:
        typer.echo("已取消")
        return

    deleted = 0
    for path in jpg_orphans.values():
        try:
            path.unlink(missing_ok=True)
            deleted += 1
        except OSError:
            pass
    for path in raw_orphans.values():
        try:
            path.unlink(missing_ok=True)
            deleted += 1
        except OSError:
            pass
    typer.secho(f"\n✓ 已删除 {deleted} 个文件", fg=typer.colors.GREEN)


@app.command()
def organize(
    path: Optional[str] = typer.Argument(None, help="照片所在目录，默认当前目录"),
    force: bool = typer.Option(False, "--force", help="跳过确认直接移动"),
):
    """整理照片 - 将 RAW 和 JPG 分别移动到 RAW/ 和 JPG/ 文件夹"""
    directory = Path(path) if path else Path.cwd()
    if not directory.exists():
        typer.echo(f"错误: 目录不存在: {directory}")
        raise typer.Exit(1)

    typer.echo(f"\n📁 扫描目录: {directory}\n")
    raw_files, jpg_files = scan_photos(directory)

    if not raw_files and not jpg_files:
        typer.echo("未找到 RAW 或 JPG 文件")
        raise typer.Exit(0)

    typer.echo(f"  发现 {len(raw_files)} 个 RAW 文件")
    typer.echo(f"  发现 {len(jpg_files)} 个 JPG 文件")
    typer.echo(f"\n  目标: {directory}/RAW/ 和 {directory}/JPG/")

    organize_photos(directory, interactive=not force)


@app.command()
def sync(
    path: Optional[str] = typer.Argument(None, help="照片目录（含 RAW/ 和 JPG/ 子文件夹），默认当前目录"),
    force: bool = typer.Option(False, "--force", help="跳过确认直接删除"),
    both: bool = typer.Option(False, "--both", "-b", help="双向同步：同时删除孤立 RAW 和 JPG"),
):
    """同步删除 - 检测并清理孤立文件"""
    directory = Path(path) if path else Path.cwd()
    if not directory.exists():
        typer.echo(f"错误: 目录不存在: {directory}")
        raise typer.Exit(1)

    typer.echo(f"\n🔍 检查目录: {directory}\n")
    sync_photos(directory, interactive=not force, both=both)


@app.command()
def check(
    path: Optional[str] = typer.Argument(None, help="照片目录，默认当前目录"),
):
    """检查 RAW 和 JPG 文件夹的一致性"""
    directory = Path(path) if path else Path.cwd()
    raw_dir = directory / "RAW"
    jpg_dir = directory / "JPG"

    if not raw_dir.exists():
        typer.echo(f"错误: RAW 文件夹不存在: {raw_dir}")
        raise typer.Exit(1)
    if not jpg_dir.exists():
        typer.echo(f"错误: JPG 文件夹不存在: {jpg_dir}")
        raise typer.Exit(1)

    raw_names = {f.stem for f in raw_dir.iterdir() if f.is_file() and not f.name.startswith('._')}
    jpg_names = {f.stem for f in jpg_dir.iterdir() if f.is_file() and not f.name.startswith('._')}

    only_raw = jpg_names - raw_names
    only_jpg = raw_names - jpg_names

    typer.echo(f"\n📊 文件统计:")
    typer.echo(f"  RAW: {len(raw_names)} 个")
    typer.echo(f"  JPG: {len(jpg_names)} 个")

    if not only_raw and not only_jpg:
        typer.secho("\n✓ 两边文件完全一致", fg=typer.colors.GREEN)
    else:
        if only_raw:
            typer.secho(f"\n⚠ {len(only_raw)} 个文件只在 JPG 中存在:", fg=typer.colors.YELLOW)
            for name in sorted(only_raw)[:10]:
                typer.echo(f"  • {name}")
            if len(only_raw) > 10:
                typer.echo(f"  ... 还有 {len(only_raw) - 10} 个")

        if only_jpg:
            typer.secho(f"\n⚠ {len(only_jpg)} 个文件只在 RAW 中存在:", fg=typer.colors.YELLOW)
            for name in sorted(only_jpg)[:10]:
                typer.echo(f"  • {name}")
            if len(only_jpg) > 10:
                typer.echo(f"  ... 还有 {len(only_jpg) - 10} 个")


if __name__ == "__main__":
    app()