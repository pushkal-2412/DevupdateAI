import re
from typing import Dict, Any, Optional
import datetime

class ReleaseProcessor:
    """
    Cleans, normalizes, and extracts structural indicators from real software release notes.
    Preserves original raw content for full verifiability.
    """

    SECURITY_KEYWORDS = [
        r'\bcve-\d{4}-\d+\b',
        r'\bvulnerabilit(y|ies)\b',
        r'\bsecurity\s+(fix|patch|update|advisory|issue)\b',
        r'\bdenial\s+of\s+service\b',
        r'\bxss\b',
        r'\bsql\s+injection\b',
        r'\bmalicious\b',
        r'\bexploit\b',
        r'\bpatch(ed)?\s+security\b'
    ]

    BREAKING_KEYWORDS = [
        r'\bbreaking\s+change(s)?\b',
        r'\bbackward(s)?\s+incompatible\b',
        r'\bdeprecated\s+and\s+removed\b',
        r'\bno\s+longer\s+supported\b',
        r'\bremoved\s+support\s+for\b',
        r'\bmigration\s+(guide|required|steps)\b',
        r'\bdrop(ped)?\s+support\b',
        r'\bincompatible\s+with\b'
    ]

    FEATURE_KEYWORDS = [
        r'\bnew\s+feature(s)?\b',
        r'\bfeature(s)?\b',
        r'\bintroduce(d|s)?\b',
        r'\badded\s+support\b',
        r'\benhancement(s)?\b',
        r'\bmajor\s+improvements?\b'
    ]

    def clean_content(self, text: str) -> str:
        """Removes HTML tags, comments, script tags, and excessive whitespaces."""
        if not text:
            return ""

        # Remove scripts, styles and HTML tags
        text = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Remove repetitive separator lines and excessive hashes
        text = re.sub(r'^[=\-_*]{3,}\s*$', '', text, flags=re.MULTILINE)

        # Collapse excessive blank lines
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def extract_version(self, text: str, fallback_title: str = "") -> str:
        """Extracts version pattern like 3.12.1 or v15.0.0 or 0.115.0."""
        search_target = f"{fallback_title} {text[:300]}"
        match = re.search(r'\b(v?\d+\.\d+(\.\d+)?(-[a-zA-Z0-9.]+)?)\b', search_target)
        if match:
            return match.group(1).lstrip("v")
        return "Unknown Version"

    def normalize_date(self, date_str: Optional[str]) -> Optional[str]:
        """Parses common date formats into ISO YYYY-MM-DD."""
        if not date_str:
            return None
        date_str = date_str.strip()

        # Try ISO format YYYY-MM-DD (e.g. 2024-10-07 or 2024-10-07T12:00:00Z)
        iso_match = re.search(r'(\d{4}-\d{2}-\d{2})', date_str)
        if iso_match:
            return iso_match.group(1)

        # Try common English formats like October 7, 2024 or 7 Oct 2024
        for fmt in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%d %b %Y", "%Y/%m/%d"):
            try:
                dt = datetime.datetime.strptime(date_str, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue

        return date_str[:50]

    def detect_security(self, text: str) -> bool:
        """Detects if real release content explicitly mentions security fixes or CVEs."""
        lower = text.lower()
        return any(re.search(pat, lower) for pat in self.SECURITY_KEYWORDS)

    def detect_breaking(self, text: str) -> bool:
        """Detects if real release content mentions breaking changes or incompatibilities."""
        lower = text.lower()
        return any(re.search(pat, lower) for pat in self.BREAKING_KEYWORDS)

    def detect_features(self, text: str) -> bool:
        """Detects mentions of new features."""
        lower = text.lower()
        return any(re.search(pat, lower) for pat in self.FEATURE_KEYWORDS)

    def process_release_data(
        self,
        software_name: str,
        title: str,
        raw_text: str,
        source_url: str,
        date_str: Optional[str] = None
    ) -> Dict[str, Any]:
        """Cleans and structure real collected release info."""
        cleaned = self.clean_content(raw_text)
        version = self.extract_version(raw_text, fallback_title=title)
        normalized_date = self.normalize_date(date_str)
        has_sec = self.detect_security(cleaned)
        has_break = self.detect_breaking(cleaned)

        return {
            "software_name": software_name,
            "version": version,
            "title": title.strip() or f"{software_name} {version}",
            "release_date": normalized_date,
            "raw_content": raw_text,
            "cleaned_content": cleaned,
            "source_url": source_url,
            "has_security_updates": has_sec,
            "has_breaking_changes": has_break
        }

release_processor = ReleaseProcessor()
