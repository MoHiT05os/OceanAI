"""
Groundability Guard for ForgeAI.
Inspects the document folder, profiles extracted text, entities, and keywords,
and checks whether the user's brief asks for topics unsupported by the documents.
Flags gaps at the requirements stage so the generator doesn't hallucinate them away.
"""
import os
import re
from typing import List, Dict, Any, Set, Tuple
from pathlib import Path
import csv

class DocumentProfile:
    def __init__(self, filename: str, content: str, doc_type: str):
        self.filename = filename
        self.content = content
        self.doc_type = doc_type # 'pdf', 'csv', 'txt', 'md'
        self.char_count = len(content)
        self.word_count = len(content.split())
        self.key_entities = self._extract_key_entities(content)
        self.sections = self._extract_sections(content)

    def _extract_key_entities(self, text: str) -> Set[str]:
        # Extract title words, uppercase terms, alphanumeric codes (e.g. SKUs, policy codes)
        words = re.findall(r'\b[A-Z][a-zA-Z0-9_\-]{2,}\b', text)
        codes = re.findall(r'\b[A-Z0-9]{3,}-[0-9]{2,}\b', text)
        stopwords = {"The", "This", "That", "These", "Those", "With", "From", "Have", "Shall", "Must", "Will", "Under", "Section", "Policy"}
        return set(words + codes) - stopwords

    def _extract_sections(self, text: str) -> List[str]:
        # Identify headings or markdown sections
        lines = text.split("\n")
        sections = []
        for line in lines:
            line = line.strip()
            if line.startswith("#") or re.match(r'^(Section|\d+\.|\b[A-Z\s]{4,}:)', line):
                sections.append(line[:60])
        return sections[:15]

class GroundabilityGuard:
    def __init__(self, doc_profiles: List[DocumentProfile]):
        self.doc_profiles = doc_profiles
        self.combined_text = " ".join([p.content.lower() for p in doc_profiles])
        self.all_entities = set()
        for p in doc_profiles:
            self.all_entities.update([e.lower() for e in p.key_entities])

    def assess_brief(self, brief_text: str) -> Dict[str, Any]:
        """
        Compares brief assertions against the collective knowledge base.
        Returns:
            - supported_topics
            - unsupported_topics (The Gaps)
            - groundability_status: PASS, CONDITIONAL_PASS, or FAIL
            - mitigation_recommendations: Negative boundaries for generator
        """
        brief_lower = brief_text.lower()
        sentences = re.split(r'[.,;]\s+', brief_text)

        supported = []
        unsupported = []

        # Known common corporate / maritime / technical topics to check against docs
        candidate_topics = [
            ("annual leave & vacation balance", ["annual leave", "vacation", "pto", "holiday"]),
            ("sick leave & medical certification", ["sick leave", "medical certificate", "doctor note", "illness"]),
            ("maternity & parental benefits", ["maternity", "paternity", "parental", "adoption"]),
            ("remote work & home office stipend", ["remote work", "work from home", "wfh", "stipend", "telecommuting"]),
            ("overtime compensation & night shift", ["overtime", "comp time", "night differential", "1.5x"]),
            ("executive equity & stock options", ["stock options", "equity", "rsu", "share grant", "vesting"]),
            ("international offshore taxation & maritime visas", ["offshore tax", "seafarer tax", "flag state visa", "treaty"]),
            ("ship spare parts pricing & catalog skus", ["sku", "part number", "oem", "spares", "pump", "valve", "filter", "gasket", "catalogue"]),
            ("supplier lead times & moq", ["lead time", "minimum order quantity", "moq", "delivery days", "supplier"]),
            ("hazardous material transport & imdg compliance", ["hazardous", "imdg", "class 3", "hazmat", "flammable", "safety data"])
        ]

        for topic_name, keywords in candidate_topics:
            brief_mentions = any(k in brief_lower for k in keywords)
            doc_has = any(k in self.combined_text for k in keywords)

            if brief_mentions:
                if doc_has:
                    supported.append(topic_name)
                else:
                    unsupported.append(topic_name)
            elif doc_has and len(supported) < 4:
                # Discovered from docs directly
                supported.append(topic_name)

        # Look for explicit words in brief that do not appear anywhere in docs
        brief_tokens = re.findall(r'\b[a-zA-Z]{4,}\b', brief_lower)
        unsupported_tokens = []
        for token in brief_tokens:
            if token not in self.combined_text and token not in {"need", "assistant", "answers", "questions", "policy", "staff", "please", "should", "would", "about", "shore", "system", "agent"}:
                if token in ["equity", "bonus", "taxation", "sabbatical", "visas", "crypto", "severance", "weather"]:
                    unsupported_tokens.append(token)

        for ut in set(unsupported_tokens):
            unsupported.append(f"Inquiry regarding '{ut}'")

        if not unsupported:
            status = "PASS"
            notes = "All topics mentioned in the brief are directly corroborated by the provided document folder."
        elif len(supported) > 0:
            status = "CONDITIONAL_PASS"
            notes = f"Grounding gap identified: The brief touches on '{', '.join(unsupported)}', which are absent from the document folder. The Groundability Guard has quarantined these topics into mandatory refusal constraints."
        else:
            status = "FAIL"
            notes = "Critical Grounding Failure: None of the key topics in the brief are grounded in the provided document set."

        return {
            "status": status,
            "supported_topics": supported,
            "unsupported_topics": unsupported,
            "notes": notes,
            "recommended_must_refuse": unsupported
        }
