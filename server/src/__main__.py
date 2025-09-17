import typer

app = typer.Typer()


@app.command()
def hello():
    print("Hello, World!")


@app.command()
def mcp():
    from . import mcp

    mcp.main()


if __name__ == "__main__":
    app()
