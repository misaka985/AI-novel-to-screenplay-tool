"""
AI 小说转剧本工具 - 命令行入口
用法：python main.py <小说文件路径>
"""
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from novel_parser import load_novel_file, parse_novel
from screenplay_converter import convert_novel
from yaml_writer import write_yaml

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

    # 7. 完成
    console.print(Panel.fit(
        f"[bold green]转换完成！[/bold green]\n\n"
        f"输出文件：[cyan]{output_file}[/cyan]\n"
        f"章节数：{len(chapters)}\n"
        f"角色数：{len(screenplay.get('characters', []))}\n"
        f"场景数：{len(screenplay.get('scenes', []))}\n\n"
        f"[dim]你可以直接编辑 YAML 文件来打磨剧本。[/dim]",
        title="完成",
        border_style="green",
    ))


if __name__ == "__main__":
    main()
