from typing import Optional

import typer

from ...branch import BranchSync
from ..context import ctx
from ..display import console
from .hypothesis import _find_hypothesis

app = typer.Typer(help="Синхронизация кода между ветками")


@app.command("diff")
def diff(
    hyp_id1: str = typer.Argument(..., help="ID первой гипотезы"),
    hyp_id2: str = typer.Argument(..., help="ID второй гипотезы"),
    stage_ref1: str = typer.Option(..., "--stage1", "-s1", help="Этап первой гипотезы"),
    stage_ref2: Optional[str] = typer.Option(None, "--stage2", "-s2", help="Этап второй гипотезы (по умолчанию = stage1)"),
):
    """Показать diff кода между двумя гипотезами."""
    stage1 = ctx.require_stage(stage_ref1)
    stage2 = ctx.require_stage(stage_ref2 or stage_ref1)
    hyp1 = _find_hypothesis(hyp_id1)
    hyp2 = _find_hypothesis(hyp_id2)

    syncer = BranchSync(ctx.db, ctx.ws)
    if stage1.id == stage2.id:
        diffs = syncer.diff(stage1, hyp1, hyp2)
    else:
        diffs = syncer.diff_between_stages(stage1, hyp1, stage2, hyp2)

    if not diffs:
        console.print("[green]Различий нет.[/]")
        return

    console.print(f"[bold]Diff:[/] {hyp1.title[:40]} → {hyp2.title[:40]}")
    console.print(syncer.format_diff(diffs))


@app.command("sync")
def sync(
    source_id: str = typer.Argument(..., help="ID гипотезы-источника"),
    target_id: str = typer.Argument(..., help="ID гипотезы-цели"),
    source_stage: str = typer.Option(..., "--from-stage", help="Этап источника"),
    target_stage: str = typer.Option(..., "--to-stage", help="Этап цели"),
    files: Optional[str] = typer.Option(None, "--files", "-f", help="Список файлов через запятую (все — по умолчанию)"),
):
    """Скопировать файлы из одной ветки в другую."""
    src_stage = ctx.require_stage(source_stage)
    dst_stage = ctx.require_stage(target_stage)
    src_hyp = _find_hypothesis(source_id)
    dst_hyp = _find_hypothesis(target_id)

    files_list = [f.strip() for f in files.split(",")] if files else None
    syncer = BranchSync(ctx.db, ctx.ws)
    copied = syncer.sync_files(src_stage, src_hyp, dst_stage, dst_hyp, files_list)

    console.print(f"[green]✓ Скопировано файлов:[/] {len(copied)}")
    for f in copied:
        console.print(f"  {f}")


@app.command("resync")
def resync(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s"),
):
    """Подтянуть обновления из upstream-этапов в workspace гипотезы."""
    from ...pipeline import WorkspaceInheritance
    stage = ctx.require_stage(stage_ref)
    hyp = _find_hypothesis(hyp_id)
    inheritance = WorkspaceInheritance(ctx.db, ctx.ws)

    with console.status("Синхронизирую..."):
        synced = inheritance.resync_from_upstream(stage, hyp)

    console.print(f"[green]✓ Синхронизировано файлов:[/] {len(synced)}")
    for f in synced[:20]:
        console.print(f"  {f}")
