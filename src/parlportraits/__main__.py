import argparse
from http.client import HTTPException

from . import download, list_countries


def main(argv=None):
    parser = argparse.ArgumentParser(description="Get a versioned ParlPortraits dataset.")
    commands = parser.add_subparsers(dest="command", required=True)
    list_parser = commands.add_parser("list", help="List available country codes")
    download_parser = commands.add_parser("download", help="Download one country's files")
    for command in (list_parser, download_parser):
        command.add_argument("--version", required=True, help="Dataset tag (e.g. data-v1.0.0) or demo")
        command.add_argument("--repo", metavar="OWNER/REPO", help="Public GitHub dataset repository")
    download_parser.add_argument("--country", required=True, help="Two-letter country code")
    download_parser.add_argument("--output", default="data", help="Output folder (default: data)")
    download_parser.add_argument("--images", action="store_true", help="Also save the portrait ZIP")
    args = parser.parse_args(argv)

    try:
        if args.command == "list":
            for country in list_countries(version=args.version, repo=args.repo):
                print(country)
        else:
            paths = download(args.country, args.output, version=args.version, repo=args.repo, images=args.images)
            for kind, path in paths.items():
                print(f"{kind}\t{path}")
    except (HTTPException, OSError, ValueError) as error:
        parser.exit(1, f"parlportraits: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
