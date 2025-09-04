#!/usr/bin/env python3
"""Command Line Interface for Nursing Blog Analyzer."""

import click
import json
import sys
import asyncio
from pathlib import Path
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm

from .core.analyzer import NursingBlogAnalyzer
from .config.settings import Settings
from .utils.helpers import validate_url, load_urls_from_file

console = Console()

@click.group()
@click.version_option()
def cli():
    """Nursing Blog Analyzer - Analyze travel nursing blogs and hospital reviews."""
    pass

@cli.command()
def configure():
    """Configure LLM credentials and settings."""
    console.print(Panel.fit("🏥 Nursing Blog Analyzer Configuration", style="bold blue"))
    
    settings = Settings()
    
    # Choose LLM provider
    provider = Prompt.ask(
        "Choose LLM provider",
        choices=["azure_openai", "openai"],
        default="azure_openai"
    )
    
    if provider == "azure_openai":
        console.print("\n[bold cyan]Azure OpenAI Configuration[/bold cyan]")
        endpoint = Prompt.ask("Azure OpenAI Endpoint")
        api_key = Prompt.ask("Azure OpenAI API Key", password=True)
        api_version = Prompt.ask("API Version", default="2024-04-01-preview")
        deployment = Prompt.ask("Deployment Name", default="gpt-4o")
        
        settings.update_azure_config(endpoint, api_key, api_version, deployment)
        
    else:
        console.print("\n[bold cyan]OpenAI Configuration[/bold cyan]")
        api_key = Prompt.ask("OpenAI API Key", password=True)
        model = Prompt.ask("Model", default="gpt-4")
        
        settings.update_openai_config(api_key, model)
    
    settings.save()
    console.print("✅ Configuration saved successfully!", style="green")

@cli.command()
@click.option('--url', '-u', help='URL to analyze')
@click.option('--output', '-o', help='Output file path (JSON)')
@click.option('--format', '-f', type=click.Choice(['json', 'table']), default='table', help='Output format')
def analyze_hospital(url: Optional[str], output: Optional[str], format: str):
    """Analyze hospital reviews from supported sources."""
    
    if not url:
        url = Prompt.ask("Enter hospital URL to analyze")
    
    if not validate_url(url):
        console.print("❌ Invalid URL provided", style="red")
        sys.exit(1)
    
    console.print(f"🔍 Analyzing hospital: {url}")
    
    try:
        settings = Settings()
        analyzer = NursingBlogAnalyzer(settings)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing hospital...", total=None)
            result = asyncio.run(analyzer.analyze_hospital(url))
            progress.remove_task(task)
        
        if format == 'json':
            _output_json(result, output)
        else:
            _display_hospital_table(result)
            
    except Exception as e:
        console.print(f"❌ Error analyzing hospital: {str(e)}", style="red")
        sys.exit(1)

@cli.command()
@click.option('--url', '-u', help='Blog URL to analyze')
@click.option('--output', '-o', help='Output file path (JSON)')
@click.option('--format', '-f', type=click.Choice(['json', 'table']), default='table', help='Output format')
def analyze_blog(url: Optional[str], output: Optional[str], format: str):
    """Analyze travel nursing blog posts."""
    
    if not url:
        url = Prompt.ask("Enter blog URL to analyze")
    
    if not validate_url(url):
        console.print("❌ Invalid URL provided", style="red")
        sys.exit(1)
    
    console.print(f"📖 Analyzing blog: {url}")
    
    try:
        settings = Settings()
        analyzer = NursingBlogAnalyzer(settings)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing blog...", total=None)
            result = asyncio.run(analyzer.analyze_blog(url))
            progress.remove_task(task)
        
        if format == 'json':
            _output_json(result, output)
        else:
            _display_blog_table(result)
            
    except Exception as e:
        console.print(f"❌ Error analyzing blog: {str(e)}", style="red")
        sys.exit(1)

@cli.command()
@click.option('--file', '-f', required=True, help='File containing URLs (one per line)')
@click.option('--output', '-o', help='Output file path (JSON)')
@click.option('--type', '-t', type=click.Choice(['hospital', 'blog', 'auto']), default='auto', help='Analysis type')
@click.option('--max-concurrent', '-c', default=5, help='Maximum concurrent requests')
def batch_analyze(file: str, output: Optional[str], type: str, max_concurrent: int):
    """Analyze multiple URLs from a file."""
    
    file_path = Path(file)
    if not file_path.exists():
        console.print(f"❌ File not found: {file}", style="red")
        sys.exit(1)
    
    urls = load_urls_from_file(file_path)
    if not urls:
        console.print("❌ No valid URLs found in file", style="red")
        sys.exit(1)
    
    console.print(f"📊 Batch analyzing {len(urls)} URLs")
    
    try:
        settings = Settings()
        analyzer = NursingBlogAnalyzer(settings)
        
        with Progress(console=console) as progress:
            task = progress.add_task("Processing URLs...", total=len(urls))
            results = asyncio.run(
                analyzer.batch_analyze(urls, type, max_concurrent, progress, task)
            )
        
        _output_json(results, output)
        
        # Show summary
        console.print(f"\n✅ Processed {len(results)} URLs successfully")
        
    except Exception as e:
        console.print(f"❌ Error in batch analysis: {str(e)}", style="red")
        sys.exit(1)

@cli.command()
def interactive():
    """Interactive mode for analyzing nursing content."""
    
    console.print(Panel.fit("🏥 Welcome to Nursing Blog Analyzer", style="bold blue"))
    
    while True:
        console.print("\n[bold cyan]What would you like to do?[/bold cyan]")
        
        choices = [
            "1. Analyze a hospital review page",
            "2. Analyze a travel nursing blog post", 
            "3. Batch analyze multiple URLs",
            "4. Configure LLM settings",
            "5. Exit"
        ]
        
        for choice in choices:
            console.print(f"  {choice}")
        
        selection = Prompt.ask("\nEnter your choice", choices=["1", "2", "3", "4", "5"])
        
        if selection == "1":
            analyze_hospital(None, None, 'table')
        elif selection == "2":
            analyze_blog(None, None, 'table')
        elif selection == "3":
            file_path = Prompt.ask("Enter path to URLs file")
            batch_analyze(file_path, None, 'auto', 5)
        elif selection == "4":
            configure()
        elif selection == "5":
            console.print("👋 Goodbye!", style="green")
            break

def _output_json(data, output_file: Optional[str]):
    """Output data as JSON."""
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        console.print(f"✅ Results saved to {output_file}", style="green")
    else:
        console.print(json.dumps(data, indent=2, ensure_ascii=False))

def _display_hospital_table(result: dict):
    """Display hospital analysis in a formatted table."""
    
    # Extract summary data (similar to blog display)
    summary = result.get('summary', {})
    
    table = Table(title=f"Hospital Analysis: {summary.get('hospital_name', 'Unknown')}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    
    # Basic info
    table.add_row("Hospital Name", summary.get('hospital_name', 'N/A'))
    table.add_row("Overall Rating", f"{summary.get('overall_rating', 'N/A')}/10")
    table.add_row("Total Score", str(summary.get('total_score', 'N/A')))
    table.add_row("Review Count", str(summary.get('review_count', 0)))
    table.add_row("Content Length", f"{len(result.get('raw_data', {}).get('content', ''))} chars")
    table.add_row("Source", result.get('source', 'N/A'))
    
    console.print(table)
    
    # Summary from LLM analysis
    llm_analysis = result.get('llm_analysis', {})
    if llm_analysis.get('summary'):
        console.print(f"\n[bold blue]Summary:[/bold blue]")
        console.print(f"  {llm_analysis.get('summary')}")
    
    # LLM Analysis details
    llm_analysis = result.get('llm_analysis', {})
    if llm_analysis:
        if summary.get('positive_aspects'):
            console.print(f"\n[bold green]Positive Aspects:[/bold green]")
            for positive in summary.get('positive_aspects', []):
                console.print(f"  ✅ {positive}")
        
        if summary.get('negative_aspects'):
            console.print(f"\n[bold red]Negative Aspects:[/bold red]")
            for negative in summary.get('negative_aspects', []):
                console.print(f"  ❌ {negative}")
        
        if summary.get('key_themes'):
            console.print(f"\n[bold cyan]Key Themes:[/bold cyan]")
            for theme in summary.get('key_themes', []):
                console.print(f"  💡 {theme}")
        
        if summary.get('recommendation'):
            console.print(f"\n[bold blue]Recommendation:[/bold blue]")
            console.print(f"  {summary.get('recommendation')}")
        
        # Confidence score
        confidence = summary.get('confidence_score', 0)
        if confidence:
            console.print(f"\n[bold blue]Confidence Score:[/bold blue] {confidence:.1%}")

def _display_blog_table(result: dict):
    """Display blog analysis in a formatted table."""
    
    # Extract summary data
    summary = result.get('summary', {})
    
    table = Table(title="Blog Analysis")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    
    table.add_row("Title", summary.get('title', 'N/A'))
    table.add_row("Sentiment", summary.get('sentiment', 'N/A'))
    table.add_row("Rating", f"{summary.get('rating', 'N/A')}/10")
    table.add_row("Comments", str(summary.get('comment_count', 0)))
    table.add_row("Content Length", f"{len(result.get('content', ''))} chars")
    table.add_row("Source", result.get('source', 'N/A'))
    
    console.print(table)
    
    # Summary text from LLM analysis
    llm_analysis = result.get('llm_analysis', {})
    if llm_analysis.get('summary'):
        console.print(f"\n[bold blue]Summary:[/bold blue]")
        console.print(f"  {llm_analysis.get('summary')}")
    elif summary.get('summary'):
        console.print(f"\n[bold blue]Summary:[/bold blue]")
        console.print(f"  {summary.get('summary')}")
    elif summary.get('summary_text'):
        console.print(f"\n[bold blue]Summary:[/bold blue]")
        console.print(f"  {summary.get('summary_text')}")
    
    # Key insights
    if summary.get('key_insights'):
        console.print(f"\n[bold cyan]Key Insights:[/bold cyan]")
        for insight in summary.get('key_insights', []):
            console.print(f"  💡 {insight}")
    
    if summary.get('positive_points'):
        console.print(f"\n[bold green]Positive Points:[/bold green]")
        for point in summary.get('positive_points', []):
            console.print(f"  ✅ {point}")
    
    if summary.get('complaints'):
        console.print(f"\n[bold red]Complaints:[/bold red]")
        for complaint in summary.get('complaints', []):
            console.print(f"  ❌ {complaint}")
    
    if summary.get('recommendations'):
        console.print(f"\n[bold yellow]Recommendations:[/bold yellow]")
        for rec in summary.get('recommendations', []):
            console.print(f"  💡 {rec}")
    
    # Confidence score
    confidence = summary.get('confidence_score', 0)
    if confidence:
        console.print(f"\n[bold blue]Confidence Score:[/bold blue] {confidence:.1%}")

def main():
    """Main entry point for the CLI."""
    try:
        # Check if configuration exists
        settings = Settings()
        if not settings.is_configured():
            console.print("⚠️  No configuration found. Please run configuration first.", style="yellow")
            if Confirm.ask("Would you like to configure now?"):
                configure()
            else:
                sys.exit(1)
        
        # Start interactive mode by default
        interactive()
        
    except KeyboardInterrupt:
        console.print("\n👋 Interrupted by user", style="yellow")
        sys.exit(0)
    except Exception as e:
        console.print(f"❌ Unexpected error: {str(e)}", style="red")
        sys.exit(1)

if __name__ == '__main__':
    main()
