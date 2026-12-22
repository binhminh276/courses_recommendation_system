import re
import pandas as pd

ENGLISH_STOPWORDS = {

    "and", "or", "in", "on", "at", "to", "for", "with", "from", "by", "about",
    "as", "into", "like", "through", "after", "over", "between", "out",
    "against", "the", "a", "an", "this", "that", "these", "those", "my",
    "your", "their", "you", "we", "they", "i", "he", "she", "it", "me",
    "him", "her", "us", "them", "is", "are", "was", "were", "be", "been",
    "being", "has", "have", "had", "will", "would", "can", "could", "should",
    "shall", "may", "might", "must", "do", "does", "did", "of", "up", "down",
    "off", "not", "no", "so", "if", "when", "while", "where", "why", "how",

    "learn", "learning", "build", "building", "using", "use", "uses", "what",
    "introduction", "guide", "course", "complete", "master", "mastery",
    "skills", "skill", "understand", "understanding", "overview",
    "fundamentals", "hands-on", "practical", "basic", "basics", "advanced",
    "step", "project", "projects", "online", "training", "tutorial",
    "practice", "create", "creating", "develop", "developer", "development",
    "engineer", "engineering", "professional", "certified", "free",
    "knowledge", "all", "also", "more", "concepts", "concept", "tools",
    "tool", "help", "experience", "work", "world", "real", "level", "best",
    "make", "many", "well", "way", "need", "take", "give", "much", "part",
    "time", "day", "days", "year", "years", "good", "great", "new",
}

GENERIC_CONTENT_WORDS = {
    "students", "student", "question", "questions", "content", "support",
    "course", "courses", "lesson", "lessons", "topic", "topics", "learners",
    "learner", "instructor", "instructors", "module", "modules", "beginner",
    "beginners", "assignment", "assignments", "quiz", "quizzes", "purpose",
    "right", "cluster", "run", "stop", "manage", "business", "practices",
    "unique", "problems", "features", "modern", "built", "design",
    "managing", "requirements", "performance", "use", "case", "help",
    "world", "real", "level", "best", "part", "time", "good", "great", "new",
}

CONJUNCTION_PREPOSITION_CLOSED_CLASS = {
    "and", "or", "of", "in", "for", "with", "to", "the", "a", "an",
}

def contains_internal_function_word(words: list) -> bool:
    if len(words) <= 1:
        return False
    middle = [w.lower() for w in words[1:-1]]
    return any(w in CONJUNCTION_PREPOSITION_CLOSED_CLASS for w in middle)

def is_pure_or_mixed_digit(word: str) -> bool:
    return bool(re.match(r'^\d+[\+\.]?$', word))

def stopword_ratio(words: list) -> float:
    if not words:
        return 0.0
    hits = sum(1 for w in words if w.lower() in ENGLISH_STOPWORDS)
    return hits / len(words)

def is_sentence_like(fragment: str, max_words: int = 4,
                      stopword_thresh: float = 0.25) -> bool:
    frag = fragment.strip()
    if not frag:
        return True

    words = frag.split()

    if len(words) > max_words:
        return True

    if frag.rstrip().endswith(('.', '!', '?')):
        return True

    if stopword_ratio(words) >= stopword_thresh:
        return True

    if contains_internal_function_word(words):
        return True

    if len(words) == 1:
        low = frag.lower()
        if low in GENERIC_CONTENT_WORDS:
            return True
        if is_pure_or_mixed_digit(frag):
            return True

    if words[0].lower() in {"and", "or", "for", "with", "including", "such",
                            "by", "of"}:
        return True

    return False

def clean_skill_field(val, max_words: int = 4,
                       stopword_thresh: float = 0.25) -> str:
    if pd.isna(val) or str(val).strip() == "":
        return ""
    tokens = [s.strip() for s in str(val).split(',') if s.strip()]
    seen, cleaned = set(), []
    for t in tokens:
        if is_sentence_like(t, max_words=max_words,
                             stopword_thresh=stopword_thresh):
            continue
        low = t.lower()
        if low not in seen:
            seen.add(low)
            cleaned.append(t)
    return "; ".join(cleaned)
