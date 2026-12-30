#!/usr/bin/env python3
"""Linter determinístico PT-BR (stdlib puro) para pré-checagem mecânica sem custo de IA."""

import argparse
import json
import math
import re
import sys
from pathlib import Path

CHATBOT_RE = re.compile(r"\b(?:oaicite|grok_card|utm_source=chatgpt\.com)\b", re.IGNORECASE)
EMAIL_CALQUE_RE = re.compile(
    r"espero que est[ae]\s+(?:e-mail|email|mensagem)\s+(?:o|a|te|lhe|você)\s+encontre\s+bem",
    re.IGNORECASE,
)
CALQUE_SEV3_RE = re.compile(
    r"\b(?:sem costura|endereçar\s+(?:um|o|este|esse)\s+problema|aplicar\s+para\s+(?:uma|a)\s+vaga|realizar\s+que)\b",
    re.IGNORECASE,
)
PTPT_RE = re.compile(r"\b(?:ecrã|telemóvel|utilizador|utilizadores|ficheiro|ficheiros)\b", re.IGNORECASE)
OXFORD_COMMA_RE = re.compile(r",\s+e\s+[a-záàâãéêíóôõúç]+")
REGIONAL_MARKERS_RE = re.compile(
    r"\b(?:oxente|oxe|visse|bah|tchê|uai|sô|égua|mermão)\b", re.IGNORECASE
)
CAO_MENTO_RE = re.compile(r"\b[a-záàâãéêíóôõúç]{4,}(?:ção|ções|mento|mentos)\b", re.IGNORECASE)
QUE_WORD_RE = re.compile(r"\bque\b", re.IGNORECASE)
HEADING_RE = re.compile(r"^#{1,4}\s+(.+)$", re.MULTILINE)
SMALL_PT_WORDS = {"de", "da", "do", "das", "dos", "e", "em", "na", "no", "nas", "nos", "para", "por", "com", "a", "o", "as", "os", "um", "uma"}


def _is_title_case_anglophone(heading: str) -> bool:
    words = [w.strip(".,:;!?()\"'") for w in heading.split() if w.strip(".,:;!?()\"'")]
    if len(words) < 4:
        return False
    tail = [w for w in words[1:] if w.lower() not in SMALL_PT_WORDS and w.isalpha()]
    if len(tail) < 3:
        return False
    cap_count = sum(1 for w in tail if w[0].isupper() and not w.isupper())
    return cap_count / len(tail) >= 0.75


def _sentence_lengths(text: str) -> list[int]:
    clean = re.sub(r"^#{1,6}\s+.*$", "", text, flags=re.MULTILINE)
    sents = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    lengths = [len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", s)) for s in sents]
    return [n for n in lengths if n >= 3]


def lint_text(text: str, genre: str = "geral") -> dict:
    findings: list[dict] = []

    def add(rule_id: str, sev: int, location: str, detail: str) -> None:
        findings.append({"id": rule_id, "severity": sev, "location": location, "detail": detail})

    # 1. Sobras de chatbot / artefatos (V028/V053, sev 3)
    for m in CHATBOT_RE.finditer(text):
        add("V053", 3, "documento", f"Artefato técnico/chatbot encontrado: '{m.group(0)}'.")

    # 2. Abertura de e-mail calqueada (V011, sev 3)
    if EMAIL_CALQUE_RE.search(text):
        add("V011", 3, "abertura", "Abertura de e-mail calqueada do inglês ('Espero que este e-mail o encontre bem').")

    # 3. Calques literais / falsos cognatos silenciosos (V015, sev 3)
    for m in CALQUE_SEV3_RE.finditer(text):
        add("V015", 3, "documento", f"Calque ou falso cognato do inglês detectado: '{m.group(0)}'.")

    # 4. Vazamento PT-PT (V016, sev 3)
    for m in PTPT_RE.finditer(text):
        add("V016", 3, "documento", f"Termo de português europeu (PT-PT) em texto PT-BR: '{m.group(0)}'.")

    # 5. Title Case anglófono em subtítulos (V012, sev 3 se >= 2)
    tc_headings = [m.group(1).strip() for m in HEADING_RE.finditer(text) if _is_title_case_anglophone(m.group(1).strip())]
    if len(tc_headings) >= 2:
        add("V012", 3, "subtítulos", f"{len(tc_headings)} subtítulos em Title Case anglófono (ex.: '{tc_headings[0]}').")

    words_total = len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", text))

    # 6. Vírgula de Oxford simples (V013, sev 2 se >= 2 em texto <= 800 palavras)
    ox = OXFORD_COMMA_RE.findall(text)
    if len(ox) >= 2 and genre != "formal" and words_total <= 800:
        add("V013", 2, "documento", f"{len(ox)} possíveis vírgulas antes de 'e' (verifique se não é enumeração simples; heurística não distingue sujeitos distintos nem 'e' adversativo).")

    # 7. Travessões longos U+2014 fora de início de fala de diálogo (V048)
    inline_dashes = 0
    para_dash_alert = False
    for p_block in [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]:
        p_dashes = 0
        for line in p_block.splitlines():
            stripped = line.lstrip()
            body = stripped[1:] if (genre == "ficcao" and stripped.startswith("\u2014")) else stripped
            p_dashes += body.count("\u2014")
        inline_dashes += p_dashes
        if p_dashes >= 3:
            para_dash_alert = True
    dash_density = (inline_dashes * 1000 / words_total) if words_total > 0 else 0.0
    if (words_total >= 300 and inline_dashes >= 3 and dash_density > 5) or para_dash_alert:
        add("V048", 2, "documento", f"{inline_dashes} travessões longos (U+2014) fora de abertura de diálogo ({dash_density:.1f}/1.000 palavras).")

    # 8. Checagens por parágrafo (queísmo, ecos -ção/-mento, caricatura regional)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    for idx, para in enumerate(paragraphs, 1):
        loc = f"parágrafo {idx}"
        # Ecos em -ção/-mento e queísmo (heurísticas do linter sem ID no catálogo V001-V058)
        ecos = CAO_MENTO_RE.findall(para)
        if len(ecos) >= 4:
            add("LINT-ECO", 2, loc, f"Eco sonoro de {len(ecos)} termos em -ção/-mento no mesmo parágrafo.")
        for sent in re.split(r"[.!?]+", para):
            ques = QUE_WORD_RE.findall(sent)
            if len(ques) >= 4:
                add("LINT-QUE", 2, loc, f"Queísmo: {len(ques)} ocorrências de 'que' na mesma frase.")
            reg_hits = REGIONAL_MARKERS_RE.findall(sent)
            if len(reg_hits) >= 2:
                add("LINT-REG", 3, loc, f"Possível caricatura regional: {len(reg_hits)} marcadores empilhados na mesma frase ({', '.join(reg_hits)}).")

    # 9. Variância de comprimento frasal / burstiness (V043, sev 2 em textos > 250 palavras)
    lengths = _sentence_lengths(text)
    cv = None
    if words_total > 250 and len(lengths) >= 6:
        mean = sum(lengths) / len(lengths)
        var = sum((x - mean) ** 2 for x in lengths) / len(lengths)
        cv = round(math.sqrt(var) / mean, 3) if mean > 0 else 0.0
        if cv < 0.32:
            add("V043", 2, "documento", f"Ritmo frasal uniforme (CV={cv} < 0.32 em {words_total} palavras).")

    sev3 = [f for f in findings if f["severity"] == 3]
    sev12 = [f for f in findings if f["severity"] in (1, 2)]
    passed = len(sev3) == 0 and len(sev12) < 2

    return {
        "passed": passed,
        "words": words_total,
        "sentence_cv": cv,
        "sev3_count": len(sev3),
        "sev12_count": len(sev12),
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pré-checagem determinística de vícios mecânicos em textos PT-BR."
    )
    parser.add_argument("input", help="Caminho do arquivo de texto ou '-' para ler via stdin.")
    parser.add_argument(
        "--genre",
        choices=["geral", "ficcao", "formal", "whatsapp"],
        default="geral",
        help="Gênero do texto para calibrar tolerâncias (padrão: geral).",
    )
    parser.add_argument("--json", dest="as_json", action="store_true", help="Saída estruturada em JSON.")
    args = parser.parse_args()

    try:
        if args.input == "-":
            content = sys.stdin.read()
        else:
            p = Path(args.input)
            if not p.is_file():
                print(f"ERRO: arquivo não encontrado: {p}", file=sys.stderr)
                return 2
            content = p.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERRO de leitura: {exc}", file=sys.stderr)
        return 2

    result = lint_text(content, genre=args.genre)
    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for f in result["findings"]:
            print(f"- [{f['id']} | Sev {f['severity']} | {f['location']}] {f['detail']}")
        status = "PASS" if result["passed"] else "FAIL"
        print(
            f"{status}: {result['words']} palavras | Sev3={result['sev3_count']} | Sev1-2={result['sev12_count']}"
        )

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
