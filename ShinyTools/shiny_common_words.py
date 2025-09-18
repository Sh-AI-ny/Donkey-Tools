from __future__ import annotations
from typing import List, Tuple
import re

class ShinyCommonWords:
    """
    Common Word Filter (Shiny)

    Filters a list of tags by removing common words (articles, conjunctions, etc.).
    Returns the removed common words and the filtered list.
    """
    CATEGORY     = "ShinyTools"
    FUNCTION     = "filter"
    RETURN_TYPES = ("STRING", "LIST", "STRING")
    RETURN_NAMES = ("common_words", "filtered_tags", "full_tags")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "civit_tag": ("LIST", {"forceInput": True}),
                "meta_tag_list": ("LIST", {"forceInput": True}),
            },
            "optional": {
                # Use comma-separated string for exceptions (12 most common English words)
                "exceptions": ("STRING", {"default": "the,be,to,of,and,a,in,that,have,I,it,is,for,s,her,his,he,she,on,are,top,him,they,was,is,at,this,but,from,by,with,as,we,you,do,an"}),
                "limit": ("INT", {"default": 3, "min": 1}),
            }
        }

    def filter(
        self,
        civit_tag: List[str],
        meta_tag_list: List[str],
        exceptions: str = "",
        limit: int = 3
    ) -> Tuple[str, List[str], str]:
        import re
        from collections import Counter
        # Build exception set from comma-separated string
        excs = set(w.strip().lower() for w in exceptions.split(",") if w.strip())

        common_counter = Counter()
        filtered: List[str] = []
        # Process each phrase: filter out exceptions, count remaining words, limit per phrase
        for phrase in meta_tag_list:
            if not isinstance(phrase, str):
                continue
            words = re.split(r"\W+", phrase)
            # Collect non-exception words for this phrase
            phrase_filtered: List[str] = []
            for w in words:
                lw = w.strip()
                if not lw:
                    continue
                if lw.lower() in excs:
                    continue
                # count and collect
                common_counter[lw.lower()] += 1
                phrase_filtered.append(lw)
            # apply per-phrase limit
            filtered.extend(phrase_filtered[:limit])
        # Build ordered list of common words by descending frequency groups up to 'limit' ranks
        # Map frequency to words
        freq_to_words = {}
        for w, cnt in common_counter.items():
            freq_to_words.setdefault(cnt, []).append(w)
        # Sort frequencies descending
        sorted_freqs = sorted(freq_to_words.keys(), reverse=True)
        common_list = []
        ranks = 0
        for freq in sorted_freqs:
            ranks += 1
            # sort words within this freq group alphabetically
            group = sorted(freq_to_words[freq])
            common_list.extend(group)
            if ranks >= limit:
                break
        common_str = ", ".join(common_list)
        # Cap filtered tags to 3*limit items
        max_items = 3 * limit
        filtered = filtered[:max_items]
        # Merge civit_tag list and common words into a single comma-separated string
        merged = list(civit_tag) + common_list
        # remove duplicates while preserving order
        seen = set()
        deduped = []
        for w in merged:
            if w not in seen:
                seen.add(w)
                deduped.append(w)
        full_tags_str = ", ".join(str(w) for w in deduped)
        return common_str, filtered, full_tags_str 