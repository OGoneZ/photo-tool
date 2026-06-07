#!/usr/bin/env python3
"""照片管理工具 - RAW/JPG 整理与同步"""

import typer
from pathlib import Path
from typing import Optional

app = typer.Typer(help="照片管理工具 - RAW/JPG 整理与同步")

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
        if item.is_file():
            ext = item.suffix.lower()
            if ext in RAW_EXTENSIONS:
                raw_files.append(item)
            elif ext in JPG_EXTENSIONS:
                jpg_files.append(item)

    return sorted(raw_files), sorted(jpg_files)


def organize_photos(directory: Path, dry_run: bool = False):
    """整理照片到 RAW 和 JPG 文件夹"""
    raw_files, jpg_files = scan_photos(directory)

    if not raw_files and not jpg_files:
        typer.echo(f"在 {directory} 中未找到 RAW 或 JPG 文件")
        return

    # 创建目标文件夹
    raw_dir = directory / "RAW"
    jpg_dir = directory / "JPG"

    if not dry_run:
        raw_dir.mkdir(exist_ok=True)
        jpg_dir.mkdir(exist_ok=True)

    # 移动文件
    moved_raw = 0
    moved_jpg = 0

    for f in raw_files:
        if dry_run:
            typer.echo(f"[DRY-RUN] 移动: {f.name} -> RAW/")
        else:
            f.rename(raw_dir / f.name)
            moved_raw += 1

    for f in jpg_files:
        if dry_run:
            typer.echo(f"[DRY-RUN] 移动: {f.name} -> JPG/")
        else:
            f.rename(jpg_dir / f.name)
            moved_jpg += 1

    if dry_run:
        typer.secho(f"\n模拟完成: 将移动 {moved_raw} 个 RAW 和 {moved_jpg} 个 JPG", fg=typer.colors.YELLOW)
    else:
        typer.secho(f"\n✓ 完成!", fg=typer.colors.GREEN)
        typer.echo(f"  RAW: {moved_raw} 个文件 -> {raw_dir}")
        typer.echo(f"  JPG: {moved_jpg} 个文件 -> {jpg_dir}")


def sync_photos(directory: Path, dry_run: bool = True, interactive: bool = True):
    """同步删除 - 检测 RAW 中被删除的文件，删除 JPG 中对应的文件"""
    raw_dir = directory / "RAW"
    jpg_dir = directory / "JPG"

    if not raw_dir.exists():
        typer.echo(f"错误: RAW 文件夹不存在: {raw_dir}")
        return
    if not jpg_dir.exists():
        typer.echo(f"错误: JPG 文件夹不存在: {jpg_dir}")
        return

    # 获取文件名（不含扩展名）的集合
    raw_names = {f.stem for f in raw_dir.iterdir() if f.is_file()}
    jpg_files = {f.stem: f for f in jpg_dir.iterdir() if f.is_file()}

    # 找出 JPG 中有但 RAW 中没有的文件
    to_delete = []
    for name, jpg_path in jpg_files.items():
        if name not in raw_names:
            to_delete.append((name, jpg_path))

    if not to_delete:
        typer.echo("✓ 两边文件一致，无需同步")
        return

    # 显示待删除文件
    typer.echo(f"\n发现 {len(to_delete)} 个文件在 RAW 中已被删除，JPG 中有对应文件:\n")
    for name, path in to_delete:
        typer.echo(f"  • {path.name}")

    if dry_run:
        typer.secho(f"\n✗ 模拟运行: 不会删除任何文件\n", fg=typer.colors.YELLOW)
        return

    if interactive:
        typer.echo()
        confirm = typer.confirm("确认删除这些 JPG 文件?")

    if not interactive or confirm:
        deleted = 0
        for name, path in to_delete:
            path.unlink()
            deleted += 1
        typer.secho(f"\n✓ 已删除 {deleted} 个 JPG 文件", fg=typer.colors.GREEN)
    else:
        typer.echo("已取消")


@app.command()
def organize(
    path: Optional[str] = typer.Argument(None, help="照片所在目录，默认当前目录"),
    dry_run: bool = typer.Option(False, "--dry-run", help="模拟运行，不实际移动文件"),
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

    if dry_run:
        typer.secho("\n  [DRY-RUN 模式]\n", fg=typer.colors.YELLOW)

    confirm = typer.confirm("\n确认移动?")
    if not confirm:
        typer.echo("已取消")
        raise typer.Exit(0)

    organize_photos(directory, dry_run)


@app.command()
def sync(
    path: Optional[str] = typer.Argument(None, help="照片目录（含 RAW/ 和 JPG/ 子文件夹），默认当前目录"),
    dry_run: bool = typer.Option(True, "--confirm/--dry-run", help="--confirm 执行实际删除（默认 dry-run）"),
    force: bool = typer.Option(False, "--force", help="跳过确认直接删除"),
):
    """同步删除 - 检测 RAW 中被删除的文件，删除 JPG 中对应文件"""
    directory = Path(path) if path else Path.cwd()
    if not directory.exists():
        typer.echo(f"错误: 目录不存在: {directory}")
        raise typer.Exit(1)

    typer.echo(f"\n🔍 检查目录: {directory}\n")
    sync_photos(directory, dry_run=dry_run, interactive=not force)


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

    raw_names = {f.stem for f in raw_dir.iterdir() if f.is_file()}
    jpg_names = {f.stem for f in jpg_dir.iterdir() if f.is_file()}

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