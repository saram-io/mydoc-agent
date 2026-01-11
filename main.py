import os
import sys
import shlex
from typing import Optional, List
import typer
from markitdown import MarkItDown
from pathlib import Path
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.completion import PathCompleter, NestedCompleter

app = typer.Typer(help="Personal Document Management CLI")
md = MarkItDown()

def convert_file(file_path: Path, output_dir: Optional[Path] = None):
    """Converts a single file to markdown."""
    try:
        result = md.convert(str(file_path), escape_underscores=False, escape_asterisks=False)
        md_content = result.text_content
        
        # Determine output path
        if output_dir:
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{file_path.stem}.md"
        else:
            output_file = file_path.with_suffix(".md")
            
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(md_content)
        
        typer.echo(f"Successfully converted: {file_path} -> {output_file}")
    except Exception as e:
        typer.echo(f"Error converting {file_path}: {e}", err=True)

def handle_convert(args: List[str]):
    """Handles the /convert command in the interactive shell."""
    convert_app = typer.Typer()
    
    @convert_app.command()
    def convert_cmd(
        path: Path = typer.Argument(..., help="Path to the file or directory to convert"),
        output: Optional[Path] = typer.Option(None, "--output", "-o", help="Directory to save the converted markdown files")
    ):
        # Expand user path (~)
        path = path.expanduser()
        if output:
            output = output.expanduser()
        if not path.exists():
            typer.echo(f"Error: Path '{path}' does not exist.", err=True)
            return

        if path.is_file():
            convert_file(path, output)
        elif path.is_dir():
            typer.echo(f"Converting directory: {path}")
            # MarkItDown supports a wide range of formats
            extensions = {
                # Documents
                ".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".html", ".txt",
                # Images (OCR)
                ".jpg", ".jpeg", ".png", ".bmp",
                # Audio (Transcription)
                ".mp3", ".wav", ".m4a",
                # Others
                ".zip" # MarkItDown can handle zip files of docs
            }
            for file in path.iterdir():
                if file.suffix.lower() in extensions:
                    convert_file(file, output)
        else:
            typer.echo(f"Error: '{path}' is not a file or directory.", err=True)

    try:
        # Use simple-term-menu or manual parsing if needed, but for now let's use Typer's main entry point for the sub-command logic
        # Typer expects full sys.argv style list
        convert_app(args)
    except SystemExit:
        # Typer calls sys.exit(0) on success/help, we want to stay in the loop
        pass

def show_help():
    typer.echo("\nAvailable commands:")
    typer.echo("  /convert <path> [-o <output>]  - Convert a file or directory to Markdown")
    typer.echo("  /help                          - Show this help message")
    typer.echo("  /quit, /exit                   - Exit the CLI tool\n")

def interactive_shell():
    completer = NestedCompleter.from_nested_dict({
        '/convert': PathCompleter(expanduser=True),
        '/help': None,
        '/quit': None,
        '/exit': None,
    })
    session = PromptSession(
        history=FileHistory(os.path.expanduser("~/.mydoc_history")),
        completer=completer
    )
    typer.secho("Personal Document Management CLI (Interactive Mode)", fg=typer.colors.CYAN, bold=True)
    typer.echo("Type /help for available commands, or /quit to exit.")
    
    while True:
        try:
            user_input = session.prompt(HTML('<ansicyan>mydoc ></ansicyan> ')).strip()
            if not user_input:
                continue
            
            if user_input.startswith('/'):
                parts = shlex.split(user_input)
                command = parts[0].lower()
                args = parts[1:]
                
                if command in ('/quit', '/exit'):
                    typer.echo("Goodbye!")
                    break
                elif command == '/help':
                    show_help()
                elif command == '/convert':
                    handle_convert(args)
                else:
                    typer.echo(f"Unknown command: {command}. Type /help for assistance.")
            else:
                typer.echo("Commands must start with '/'. Type /help for assistance.")
                
        except (EOFError, KeyboardInterrupt):
            typer.echo("\nGoodbye!")
            break
        except Exception as e:
            typer.echo(f"An unexpected error occurred: {e}", err=True)

@app.command()
def main(
    path: Optional[Path] = typer.Argument(None, help="Path to file or directory for direct conversion (non-interactive)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory for direct conversion")
):
    """
    Main entry point. Starts interactive shell if no path is provided.
    """
    if path:
        # Non-interactive mode
        path = path.expanduser()
        if output:
            output = output.expanduser()
        
        if not path.exists():
            typer.echo(f"Error: Path '{path}' does not exist.", err=True)
            raise typer.Exit(code=1)
        
        if path.is_file():
            convert_file(path, output)
        elif path.is_dir():
            typer.echo(f"Converting directory: {path}")
            extensions = {
                ".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".html", ".txt",
                ".jpg", ".jpeg", ".png", ".bmp", ".mp3", ".wav", ".m4a", ".zip"
            }
            for file in path.iterdir():
                if file.suffix.lower() in extensions:
                    convert_file(file, output)
        else:
            typer.echo(f"Error: '{path}' is not a file or directory.", err=True)
            raise typer.Exit(code=1)
    else:
        interactive_shell()

if __name__ == "__main__":
    app()
