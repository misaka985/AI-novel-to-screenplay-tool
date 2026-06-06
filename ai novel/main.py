"""
AI 小说转剧本工具 - 命令行入口
用法：python main.py <小说文件路径>
"""
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table

from novel_parser import load_novel_file, parse_novel
from screenplay_converter import convert_novel
from yaml_writer import write_yaml
from character_lines import extract_character_lines, export_character_lines_txt, export_character_lines_docx

console = Console()


def print_banner():
    """打印工具标题"""
    console.print(Panel.fit(
        "[bold cyan]AI 小说转剧本工具[/bold cyan]\n"
        "[dim]将小说文本自动转换为结构化 YAML 剧本[/dim]",
        border_style="cyan",
    ))


def get_input_file() -> str:
    """获取输入文件路径"""
    if len(sys.argv) > 1:
        return sys.argv[1]

    # 交互式输入
    file_path = Prompt.ask(
        "\n[cyan]请输入小说文件路径[/cyan]",
        default="examples/sample_novel.txt"
    )
    return file_path


def export_character_lines_menu(screenplay: dict, input_name: str):
    """交互式角色台词导出菜单"""
    console.print()
    if not Confirm.ask("[bold cyan]是否导出角色台词？[/bold cyan]", default=True):
        return

    characters = screenplay.get("characters", [])
    if not characters:
        console.print("[yellow]剧本中没有角色信息。[/yellow]")
        return

    # 显示角色列表
    table = Table(title="角色列表", show_header=True, header_style="bold cyan")
    table.add_column("序号", style="dim", width=6)
    table.add_column("角色名", style="cyan")
    table.add_column("定位", style="dim")
    table.add_column("描述", style="dim")

    for i, char in enumerate(characters, 1):
        table.add_row(
            str(i),
            char.get("name", ""),
            char.get("role", ""),
            char.get("description", "")[:30],
        )

    console.print()
    console.print(table)

    # 选择角色
    console.print()
    console.print("[dim]提示：输入角色序号，多个序号用逗号分隔（如：1,3），输入 0 导出全部角色[/dim]")
    choice = Prompt.ask("[cyan]请选择角色序号[/cyan]", default="0")

    selected_indices = []
    try:
        for part in choice.split(","):
            part = part.strip()
            idx = int(part)
            if idx == 0:
                selected_indices = list(range(len(characters)))
                break
            if 1 <= idx <= len(characters):
                selected_indices.append(idx - 1)
    except ValueError:
        console.print("[red]输入格式错误，已取消。[/red]")
        return

    if not selected_indices:
        console.print("[red]未选择有效角色，已取消。[/red]")
        return

    # 选择导出格式
    console.print()
    format_choice = Prompt.ask(
        "[cyan]选择导出格式[/cyan]",
        choices=["txt", "docx", "both"],
        default="txt"
    )

    # 导出
    console.print()
    for idx in selected_indices:
        char = characters[idx]
        name = char.get("name", "未知")
        # 计算台词数
        lines = extract_character_lines(screenplay, name)
        line_count = len(lines)

        if line_count == 0 and format_choice != "both":
            console.print(f"[yellow]  {name}：无台词，跳过[/yellow]")
            continue

        safe_name = name.replace(" ", "_")
        prefix = f"output/{input_name}_{safe_name}"

        if format_choice in ("txt", "both"):
            txt_path = export_character_lines_txt(screenplay, name, f"{prefix}_lines.txt")
            console.print(f"[green]✓ {name}：{line_count} 句台词 → {txt_path}[/green]")

        if format_choice in ("docx", "both"):
            docx_path = export_character_lines_docx(screenplay, name, f"{prefix}_lines.docx")
            console.print(f"[green]✓ {name}：{line_count} 句台词 → {docx_path}[/green]")

    console.print()


def main():
    print_banner()

    # 1. 获取输入文件
    file_path = get_input_file()

    if not Path(file_path).exists():
        console.print(f"[red]错误：文件不存在 - {file_path}[/red]")
        sys.exit(1)

    # 2. 读取并解析小说
    console.print(f"\n[cyan]正在读取文件：[/cyan]{file_path}")
    try:
        text = load_novel_file(file_path)
    except ValueError as e:
        console.print(f"[red]错误：{e}[/red]")
        sys.exit(1)

    console.print(f"[dim]文件大小：{len(text)} 字符[/dim]")

    # 3. 章节切分
    console.print("[cyan]正在识别章节结构...[/cyan]")
    try:
        chapters = parse_novel(text)
    except ValueError as e:
        console.print(f"[red]错误：{e}[/red]")
        sys.exit(1)

    console.print(f"[green]✓ 成功识别 {len(chapters)} 个章节：[/green]")
    for ch in chapters:
        console.print(f"  [dim]{ch.number}. {ch.title}[/dim]")

    # 4. 确认转换
    console.print()
    if not Confirm.ask("[cyan]是否开始转换？[/cyan]", default=True):
        console.print("[dim]已取消。[/dim]")
        sys.exit(0)

    # 5. 执行转换
    console.print("\n[bold cyan]开始 AI 转换...[/bold cyan]\n")
    try:
        screenplay = convert_novel(chapters)
    except ValueError as e:
        console.print(f"[red]错误：{e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]API 调用失败：{e}[/red]")
        console.print("[dim]请检查 .env 中的 API Key 配置是否正确。[/dim]")
        sys.exit(1)

    # 6. 输出 YAML
    input_name = Path(file_path).stem
    output_path = f"output/{input_name}_screenplay.yaml"

    console.print(f"\n[cyan]正在生成 YAML 剧本...[/cyan]")
    output_file = write_yaml(screenplay, output_path)

    # 计算场景总数
    total_scenes = sum(len(act.get("scenes", [])) for act in screenplay.get("acts", []))

    # 7. 完成
    console.print(Panel.fit(
        f"[bold green]转换完成！[/bold green]\n\n"
        f"输出文件：[cyan]{output_file}[/cyan]\n"
        f"章节数：{len(chapters)}\n"
        f"角色数：{len(screenplay.get('characters', []))}\n"
        f"场景数：{total_scenes}\n\n"
        f"[dim]你可以直接编辑 YAML 文件来打磨剧本。[/dim]",
        title="完成",
        border_style="green",
    ))

    # 8. 角色台词导出
    export_character_lines_menu(screenplay, input_name)


if __name__ == "__main__":
    main()
