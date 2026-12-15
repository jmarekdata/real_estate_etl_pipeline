import argparse
import subprocess
import sys


def run_step(description: str, cmd: list[str]) -> None:
    print(f"\n=== {description} ===", flush=True)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"[BLAD] Krok '{description}' zakonczyl sie kodem {result.returncode}.", file=sys.stderr)
        sys.exit(result.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orkiestrator potoku ELT Real Estate Intelligence")
    parser.add_argument(
        "--pages",
        type=int,
        default=0,
        help="Limit stron dla trybu szybkiego demo (0 = pelny crawl 30 miast)",
    )
    args = parser.parse_args()

    run_step("1/5 Uruchamianie bazy danych i kontenera dbt", ["docker", "compose", "up", "-d", "--wait", "postgres", "dbt"])

    scraper_cmd = ["docker", "compose", "run", "--rm", "scraper", "python", "-m", "scrapy", "crawl", "otodom"]
    if args.pages > 0:
        scraper_cmd.extend(["-s", f"CLOSESPIDER_PAGECOUNT={args.pages}"])
    run_step("2/5 Ekstrakcja i ladowanie ofert (Scrapy -> PostgreSQL raw)", scraper_cmd)

    run_step("3/5 Ladowanie danych referencyjnych NBP (dbt seed)", ["docker", "compose", "exec", "dbt", "dbt", "seed", "--profiles-dir", "."])
    run_step("4/5 Transformacja i scoring (dbt run)", ["docker", "compose", "exec", "dbt", "dbt", "run", "--profiles-dir", "."])
    run_step("5/5 Testy jakosci danych (dbt test)", ["docker", "compose", "exec", "dbt", "dbt", "test", "--profiles-dir", "."])

    print("\n[SUKCES] Caly potok ELT zakonczony pomyslnie!", flush=True)


if __name__ == "__main__":
    main()