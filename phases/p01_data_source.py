"""PHASE 1: DATA SOURCE (SEC EDGAR).

What lives here: the addresses of the SEC data we use and the headers every request must send.
No downloading logic here (that is Phase 2). Run this file to check you can reach the SEC:

    python -m phases.p01_data_source
"""
import phases.config as config

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"   # list of a company's filings
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"  # XBRL numbers (Phase 14)
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nodash}/{doc}"


def headers() -> dict:
    """The SEC asks for a real name and email in the User-Agent."""
    if not config.SEC_USER_AGENT or "example.com" in config.SEC_USER_AGENT:
        env = config.ROOT / ".env"
        if not env.exists():
            why = f"No file named exactly .env was found in {config.ROOT}. (Is it called .env.txt or .env.example?)"
        elif not config.SEC_USER_AGENT:
            why = f"{env} exists but has no line starting SEC_USER_AGENT=. Did you save it (Ctrl+S)?"
        else:
            why = f"{env} still contains the example text. Replace it with your real name and email."
        raise RuntimeError(
            why + "\nThe line must look like: SEC_USER_AGENT=Jane Doe jane@gmail.com"
        )
    return {"User-Agent": config.SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}


def submissions_url(cik: int) -> str:
    return SUBMISSIONS_URL.format(cik=cik)


def facts_url(cik: int) -> str:
    return FACTS_URL.format(cik=cik)


def archive_url(cik: int, accession: str, doc: str) -> str:
    """Link to the main document of one filing. The CIK is NOT zero-padded here."""
    return ARCHIVE_URL.format(cik=cik, acc_nodash=accession.replace("-", ""), doc=doc)


if __name__ == "__main__":
    import requests

    first_name, first_cik = next(iter(config.WATCHLIST.items()))
    r = requests.get(submissions_url(first_cik), headers=headers(), timeout=30)
    print("HTTP", r.status_code)
    r.raise_for_status()
    print("OK, reached the SEC. Company:", r.json()["name"])
