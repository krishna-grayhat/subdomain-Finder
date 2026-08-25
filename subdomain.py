import dns.resolver
import requests
import pyfiglet
import argparse
import signal
import sys
import json
import time
import os
from urllib.request import Request, urlopen


def pendo_track(event_name, properties=None):
    """Send a server-side track event to Pendo."""
    # TODO: Set PENDO_INTEGRATION_KEY environment variable with your Pendo integration key
    integration_key = os.environ.get("PENDO_INTEGRATION_KEY", "")
    if not integration_key:
        return
    try:
        data = json.dumps({
            "type": "track",
            "event": event_name,
            "visitorId": "system",
            "accountId": "system",
            "timestamp": int(time.time() * 1000),
            "properties": properties or {},
        }).encode("utf-8")
        req = Request(
            "https://data.pendo.io/data/track",
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-pendo-integration-key": integration_key,
            },
        )
        urlopen(req, timeout=5)
    except Exception:
        pass

class Color:
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'

text = pyfiglet.figlet_format("SubDomain Finder")
print(Color.YELLOW, text)

subdomains = []

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

# Keywords to detect in the response
keywords = ["login", "signup", "register", "dashboard", "admin"]

def get_status_code_and_size(url):
    try:
        response = requests.get(url, headers=headers, timeout=5, allow_redirects=True)
        content_length = len(response.content)
        found_keywords = [kw for kw in keywords if kw in response.text.lower()]
        return response.status_code, content_length, ", ".join(found_keywords) if found_keywords else "None"
    except requests.exceptions.RequestException:
        return None, 0, ""

def find_subdomains(domain, wordlist_file):
    global subdomains
    with open(wordlist_file, 'r') as file:
        for word in file:
            subdomain = f"{word.strip()}.{domain}"
            try:
                answers = dns.resolver.resolve(subdomain, 'A')
                subdomains.append(subdomain)

                # Check status code, size, and keywords
                url = f"http://{subdomain}"
                status_code, content_size, keywords_found = get_status_code_and_size(url)
                color = Color.GREEN if status_code == 200 else Color.RED if status_code == 404 else Color.BLUE
                print(color + f"{subdomain} -> Status: {status_code}, Size: {content_size} bytes, Keywords: {keywords_found}")
            except Exception as e:
                pass

def save_results(subdomains, output_file, was_interrupted=False):
    with open(output_file, 'w') as file:
        if subdomains:
            for subdomain in subdomains:
                file.write(subdomain + '\n')
            print(f"Results saved to {output_file}")
        else:
            file.write("No subdomains found.\n")
            print(f"No subdomains found. A file has been created: {output_file}")

    pendo_track("subdomain_results_exported", {
        "output_file": output_file,
        "subdomains_count": len(subdomains),
        "was_interrupted": was_interrupted,
    })

def handle_exit(signum, frame):
    print("\nScript interrupted. Saving results...")
    save_results(subdomains, output_file, was_interrupted=True)
    sys.exit(0)

parser = argparse.ArgumentParser(description="Enhanced Subdomain Finder Tool")
parser.add_argument("domain", help="The domain to find subdomains for.")
parser.add_argument("-o", "--output", default="found_subdomains.txt", help="File to save the results (default: found_subdomains.txt).")
parser.add_argument("-w", "--wordlist", default="subdomain.txt", help="Wordlist file (default: subdomain.txt).")
args = parser.parse_args()

signal.signal(signal.SIGINT, handle_exit)
signal.signal(signal.SIGTSTP, handle_exit)

try:
    domain = args.domain
    wordlist_file = args.wordlist
    output_file = args.output
    find_subdomains(domain, wordlist_file)
    print(f"Discovered subdomains for {domain}: {subdomains}")

    pendo_track("subdomain_scan_completed", {
        "domain": domain,
        "wordlist_file": wordlist_file,
        "subdomains_found_count": len(subdomains),
        "output_file": output_file,
    })
except Exception as e:
    print(f"An error occurred: {e}")
finally:
    save_results(subdomains, output_file)
