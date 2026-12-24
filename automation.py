import os
import random
import logging
from pathlib import Path

import yaml
import requests
from dotenv import load_dotenv


# Project paths
BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
RULES_FILE = BASE_DIR / "rules.yaml"

LOG_DIR.mkdir(exist_ok=True)


# Environment variables
load_dotenv(BASE_DIR / ".env")

BASE_URL = os.getenv("API_BASE_URL", "").rstrip("/")
USERNAME = os.getenv("API_USERNAME")
PASSWORD = os.getenv("API_PASSWORD")


# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "automation.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# Load and validate YAML rules
def load_rules():

    with open(RULES_FILE, "r") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Invalid rules.yaml configuration")

    rules = config.get("rules")

    if not isinstance(rules, list) or not rules:
        raise ValueError("No rules found in rules.yaml")

    websitecodes = set()

    for rule in rules:

        if not isinstance(rule, dict):
            raise ValueError("Invalid rule format")

        websitecode = rule.get("websitecode")

        if type(websitecode) is not int:
            raise ValueError("Invalid websitecode")

        if websitecode in websitecodes:
            raise ValueError(f"Duplicate websitecode: {websitecode}")

        websitecodes.add(websitecode)

        if not isinstance(rule.get("enabled", True), bool):
            raise ValueError(f"Invalid enabled value: {websitecode}")

        for field in ["target_proxies", "replacement_proxies"]:

            proxies = rule.get(field)

            if not isinstance(proxies, list) or not proxies:
                raise ValueError(
                    f"Websitecode {websitecode}: Invalid {field}"
                )

            if not all(isinstance(p, str) and p.strip() for p in proxies):
                raise ValueError(
                    f"Websitecode {websitecode}: Invalid proxy name"
                )

        if set(rule["target_proxies"]) & set(rule["replacement_proxies"]):
            raise ValueError(
                f"Websitecode {websitecode}: Overlapping proxy lists"
            )

        for field in ["internalAuthentication", "validationGroup"]:
            if not isinstance(rule.get(field, ""), str):
                raise ValueError(f"Invalid {field}: {websitecode}")

    return rules


# API authentication
def get_access_token(session):

    response = session.post(
        f"{BASE_URL}/token",
        data={
            "grant_type": "password",
            "username": USERNAME,
            "password": PASSWORD
        },
        timeout=30
    )

    response.raise_for_status()

    token = response.json().get("access_token")

    if not token:
        raise ValueError("Access token not found")

    return token


# Get current proxy information
def get_proxy_info(session, websitecode):

    response = session.get(
        f"{BASE_URL}/proxyinfo/{websitecode}",
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Unexpected proxy response format")

    if not isinstance(data.get("vendor"), str):
        raise ValueError("Vendor not found in API response")

    return data


# Update proxy information
def update_proxy(session, rule, new_proxy):

    websitecode = rule["websitecode"]

    payload = {
        "vendor": new_proxy,
        "internalAuthentication": rule.get(
            "internalAuthentication", ""
        ),
        "validationGroup": rule.get(
            "validationGroup", ""
        )
    }

    response = session.put(
        f"{BASE_URL}/update_proxyinfo/{websitecode}",
        json=payload,
        timeout=30
    )

    response.raise_for_status()


# Process individual rule
def process_rule(session, rule):

    websitecode = rule["websitecode"]

    if not rule.get("enabled", True):

        logger.info(
            f"Websitecode: {websitecode} | Disabled"
        )

        return

    # Get current proxy
    proxy_info = get_proxy_info(session, websitecode)

    current_proxy = proxy_info["vendor"]

    # Check target proxy
    if current_proxy not in rule["target_proxies"]:

        logger.info(
            f"Websitecode: {websitecode} | "
            f"Proxy: {current_proxy} | Skipped"
        )

        return

    # Select random replacement
    new_proxy = random.choice(
        rule["replacement_proxies"]
    )

    # Update proxy
    update_proxy(session, rule, new_proxy)

    # Verify proxy update
    updated_info = get_proxy_info(session, websitecode)

    if updated_info["vendor"] != new_proxy:
        raise ValueError("Proxy update verification failed")

    logger.info(
        f"Websitecode: {websitecode} | "
        f"{current_proxy} -> {new_proxy} | Updated"
    )


# Main workflow
def main():

    try:

        if not all([BASE_URL, USERNAME, PASSWORD]):
            raise ValueError("Missing API configuration in .env")

        rules = load_rules()

        if not any(rule.get("enabled", True) for rule in rules):
            logger.info("No enabled rules")
            return 0

        failed = False

        with requests.Session() as session:

            token = get_access_token(session)

            session.headers.update({
                "Authorization": f"Bearer {token}"
            })

            # Process all configured websitecodes
            for rule in rules:

                try:

                    process_rule(session, rule)

                except (requests.RequestException, ValueError) as error:

                    failed = True

                    logger.error(
                        f"Websitecode: {rule['websitecode']} | {error}"
                    )

        return 1 if failed else 0

    except (
        requests.RequestException,
        ValueError,
        OSError,
        yaml.YAMLError
    ) as error:

        logger.error(f"Automation failed | {error}")

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
