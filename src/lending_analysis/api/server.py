"""Uvicorn entrypoint for local development."""

import uvicorn


def main() -> None:
    uvicorn.run(
        "lending_analysis.api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()