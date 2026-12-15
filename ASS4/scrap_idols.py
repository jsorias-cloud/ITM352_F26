import argparse
import csv
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser


USER_AGENT = "ITM352MBTIScraper/1.0 (educational use)"
REQUEST_TIMEOUT = 20
GROUP_PAGES = {
    "CORTIS": "https://kprofiles.com/cortis-members-profile/",
    "BTS": "https://kprofiles.com/bts-bangtan-boys-members-profile/",
    "ILLIT": "https://kprofiles.com/illit-members-profile/",
}

class ProfileTextParser(HTMLParser):
    BLOCK_TAGS = {"br", "div", "h1", "h2", "h3", "li", "p"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def fetch_page(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        content_type = response.headers.get_content_type()
        if content_type != "text/html":
            raise ValueError(
                f"Expected an HTML page at {url}, received {content_type}."
            )
        return response.read().decode("utf-8", errors="replace")


def check_robots_permissions(urls):
    robots_url = urljoin("https://kprofiles.com/", "robots.txt")
    robots_text = fetch_page_text(robots_url)
    robots = RobotFileParser()
    robots.parse(robots_text.splitlines())
    disallowed = [url for url in urls if not robots.can_fetch(USER_AGENT, url)]
    if disallowed:
        raise PermissionError(
            "KProfiles robots.txt disallows scraping: " + ", ".join(disallowed)
        )


def fetch_page_text(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        return response.read().decode("utf-8", errors="replace")


def clean_stage_name(value):
    return value.split("(", 1)[0].strip()


def extract_idols(html, group):
    parser = ProfileTextParser()
    parser.feed(html)
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    idols = []
    current_name = None

    for index, line in enumerate(lines):
        stage_name = re.match(r"Stage Name\s*:\s*(.*)", line, re.IGNORECASE)
        if stage_name:
            name = stage_name.group(1).strip()
            if not name and index + 1 < len(lines):
                name = lines[index + 1].strip()
            current_name = clean_stage_name(name) if name else None
            continue

        mbti = re.match(r"MBTI Type\s*:\s*(.*)", line, re.IGNORECASE)
        if mbti and current_name:
            mbti_type = mbti.group(1).strip()
            if not mbti_type and index + 1 < len(lines):
                mbti_type = lines[index + 1].strip()
            if mbti_type:
                idols.append(
                    {"group": group, "name": current_name, "mbti": mbti_type}
                )
            current_name = None

    return idols


def scrape_groups():
    urls = list(GROUP_PAGES.values())
    check_robots_permissions(urls)
    idols = []

    for index, (group, url) in enumerate(GROUP_PAGES.items()):
        if index:
            time.sleep(1)
        html = fetch_page(url)
        group_idols = extract_idols(html, group)
        if not group_idols:
            raise ValueError(f"No idol names and MBTI types were found for {group}.")
        print(f"Scraped {len(group_idols)} profiles for {group}.")
        idols.extend(group_idols)

    return idols


def save_csv(idols, output_path):
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["group", "name", "mbti"])
        writer.writeheader()
        writer.writerows(idols)


def main():
    parser = argparse.ArgumentParser(
        description="Scrape idol names and MBTI types from three KProfiles group pages."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).with_name("idol_mbti.csv"),
        help="CSV output path (default: assignment4/idol_mbti.csv)",
    )
    args = parser.parse_args()

    try:
        idols = scrape_groups()
        save_csv(idols, args.output)
    except (OSError, URLError, ValueError, PermissionError) as error:
        parser.error(str(error))

    print(f"Saved {len(idols)} idol profiles to {args.output}.")


if __name__ == "__main__":
    main()