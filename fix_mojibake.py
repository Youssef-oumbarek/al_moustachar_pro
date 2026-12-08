# -*- coding: utf-8 -*-
"""Corrige le mojibake UTF-8 dans EFiling.tsx (UTF-8 interprété comme Latin-1)."""
import sys

path = r"c:\Users\youss\OneDrive\Bureau\Projet_fin_formation\frontend\src\components\EFiling.tsx"

mojibake_map = {
    "Ã©": "é",
    "Ã¨": "è",
    "Ãª": "ê",
    "Ã»": "û",
    "Ã‰": "É",
    "Ã¢": "â",
    "Ã‡": "Ç",
    "â€™": "'",
    "Ã‚": "Â",
    "Ã›": "Û",
    "ÃŠ": "Î",
    "ÃŽ": "Ï",
    "Ã…": "Å",
    "Ã–": "Ö",
    "Ã¤": "ä",
    "Ã¶": "ö",
    "Ã¼": "ü",
    "Ã€": "À",
    "Ã ": "à",
    "Ã‰": "É",
    "Ã": "Í",
    "Ã": "Ï",
    "Ã": "Ó",
    "Ã": "Ô",
    "Ã": "Õ",
    "Ã": "×",
    "Ã": "Ø",
    "Ã": "Ú",
    "Ã": "Ü",
    "Ã": "Ý",
    "Ã": "ß",
    "Ã¡": "á",
    "Ã¢": "â",
    "Ã£": "ã",
    "Ã¤": "ä",
    "Ã¥": "å",
    "Ã¦": "æ",
    "Ã§": "ç",
    "Ã¨": "è",
    "Ã©": "é",
    "Ãª": "ê",
    "Ã«": "ë",
    "Ã¬": "ì",
    "Ã­": "í",
    "Ã®": "î",
    "Ã¯": "ï",
    "Ã°": "ð",
    "Ã±": "ñ",
    "Ã²": "ò",
    "Ã³": "ó",
    "Ã´": "ô",
    "Ãµ": "õ",
    "Ã¶": "ö",
    "Ã·": "÷",
    "Ã¸": "ø",
    "Ã¹": "ù",
    "Ãº": "ú",
    "Ã»": "û",
    "Ã¼": "ü",
    "Ã½": "ý",
    "Ã¿": "ÿ",
}

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

original = content
for bad, good in mojibake_map.items():
    content = content.replace(bad, good)

if content != original:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"CORRIGÉ: {path}")
else:
    print("Aucune correction nécessaire")
sys.exit(0)
