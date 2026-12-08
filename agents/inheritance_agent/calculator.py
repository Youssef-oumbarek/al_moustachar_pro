"""Deterministic Islamic Inheritance Engine for AL-MOUSTACHAR.

Conforms to the Moroccan Family Code (Moudawana - Book VI) and the Maliki school.

Key rules implemented here:
* ``fard`` (fixed) shares for spouse, father, mother and daughters;
* ``asaba`` / ``ta'asib`` (residuary) shares for sons and for the father when
  there are no male descendants — the father receives the whole residue;
* ``awl`` (proportional reduction) when fixed shares exceed the estate;
* ``radd`` (return of the residue) when there is no residuary heir;
* an explicit ``Σ parts == 1`` guard: ``is_valid`` is never true unless the
  distributed shares add up to the whole net estate.

All user-facing strings (titles, fraction labels, notes, case type, legal
references, disclaimer) are localized in French or Arabic via ``language``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Localization
# ---------------------------------------------------------------------------

_TEXTS: Dict[str, Dict[str, object]] = {
    "fr": {
        "titles": {
            "wife": "Épouse {i}",
            "husband": "Époux",
            "father": "Père",
            "mother": "Mère",
            "son": "Fils {i}",
            "daughter": "Fille {i}",
        },
        "fractions": {
            "wife_1_8": "1/8",
            "wife_1_4": "1/4",
            "husband_1_4": "1/4",
            "husband_1_2": "1/2",
            "father_1_6": "1/6",
            "father_1_6_residue": "1/6 + Ta'asib (reliquat)",
            "father_residue": "Reliquat (Ta'asib)",
            "mother_1_6": "1/6",
            "mother_1_3": "1/3",
            "daughter_1_2": "1/2",
            "daughter_2_3": "2/3",
            "son_residue": "Ta'asib (2 parts)",
            "daughter_residue": "Ta'asib (1 part)",
            "shared": " (partagé entre {n} épouses)",
        },
        "notes": {
            "wife": "Héritière légale (mariage valide non dissous au décès)",
            "husband": "Héritier légal par fard (époux déclaré explicitement)",
            "father_fard": "Fard pur en présence de descendance masculine",
            "father_fard_daughters": "Fard en présence de filles, avec reliquat par Ta'asib",
            "father_residue": "Reliquat intégral par Ta'asib (aucun descendant mâle)",
            "mother_1_6": "Fard coranique (1/6 en présence de descendants)",
            "mother_1_3": "Fard coranique (1/3 en l'absence de descendants)",
            "daughter_fard": "Fard coranique (filles sans fils)",
            "son_residue": "Part agnatique (2 parts pour un fils)",
            "daughter_residue": "Part agnatique (1 part pour une fille)",
            "awl": "Awl — réduction proportionnelle des parts",
            "radd": "Radd — retour du reliquat aux héritiers",
        },
        "case_types": {"equitable": "équitable", "awl": "awl", "radd": "radd"},
        "case_type_labels": {
            "equitable": "Répartition équitable (somme des parts = 1)",
            "awl": "Awl — réduction proportionnelle des parts",
            "radd": "Radd — retour du reliquat aux héritiers",
        },
        "references": [
            "Art. 322 — Droits sur la succession et ordre de priorité",
            "Art. 340 et 341 — Héritage du mari et de l'épouse",
            "Art. 343 et 344 — Héritage du père et de la mère",
            "Art. 351 — Héritage par Ta'asib avec les enfants",
        ],
        "disclaimer": (
            "Ce calcul est une simulation informative conforme aux règles générales de la "
            "Moudawana (Livre VI). Toute succession réelle doit être validée par les adouls "
            "ou un tribunal compétent."
        ),
        "invalid": "Répartition invalide : aucun héritier éligible ou somme des parts ≠ 1.",
    },
    "ar": {
        "titles": {
            "wife": "الزوجة {i}",
            "husband": "الزوج",
            "father": "الأب",
            "mother": "الأم",
            "son": "الابن {i}",
            "daughter": "الابنة {i}",
        },
        "fractions": {
            "wife_1_8": "١/٨",
            "wife_1_4": "١/٤",
            "husband_1_4": "١/٤",
            "husband_1_2": "١/٢",
            "father_1_6": "١/٦",
            "father_1_6_residue": "١/٦ + تعصيب (الباقي)",
            "father_residue": "الباقي (تعصيب)",
            "mother_1_6": "١/٦",
            "mother_1_3": "١/٣",
            "daughter_1_2": "١/٢",
            "daughter_2_3": "٢/٣",
            "son_residue": "تعصيب (جزآن للذكر)",
            "daughter_residue": "تعصيب (جزء للأنثى)",
            "shared": " (مقسّمة بين {n} زوجات)",
        },
        "notes": {
            "wife": "وارثة شرعية (زواج صحيح غير منحل عند الوفاة)",
            "husband": "وارث شرعي بالفرض (الزوج مُصرّح به صراحةً)",
            "father_fard": "السدس فرضاً مع وجود ذكور من الأولاد",
            "father_fard_daughters": "السدس فرضاً مع البنات، والباقي بالتعصيب",
            "father_residue": "كل الباقي بالتعصيب (لا يوجد ذكور من الأولاد)",
            "mother_1_6": "فرض قرآني (السدس مع وجود الأولاد)",
            "mother_1_3": "فرض قرآني (الثلث عند انعدام الأولاد)",
            "daughter_fard": "فرض قرآني (بنات دون أبناء)",
            "son_residue": "نصيب تعصيبي (جزآن للابن)",
            "daughter_residue": "نصيب تعصيبي (جزء للابنة)",
            "awl": "العول — تخفيض الأنصبة تناسبياً",
            "radd": "الرد — إرجاع الباقي إلى الورثة",
        },
        "case_types": {"equitable": "عدل", "awl": "عول", "radd": "رد"},
        "case_type_labels": {
            "equitable": "توزيع عادل (مجموع الأنصبة = ١)",
            "awl": "العول — تخفيض الأنصبة تناسبياً",
            "radd": "الرد — إرجاع الباقي إلى الورثة",
        },
        "references": [
            "المادة 322 (الحقوق المتعلقة بالتركة وترتيبها)",
            "المادة 340 و 341 (ميراث الزوج والزوجة)",
            "المادة 343 و 344 (ميراث الأب والأم)",
            "المادة 351 (الإرث بالتعصيب مع الأولاد)",
        ],
        "disclaimer": (
            "هذا الحساب إرشادي وفق القواعد العامة لمدونة الأسرة (الكتاب السادس). "
            "يجب أن تُصادق على أي تركة حقيقية من طرف العدول أو محكمة مختصة."
        ),
        "invalid": "توزيع غير صالح: لا يوجد وارث مؤهل أو مجموع الأنصبة ≠ ١.",
    },
}


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class HeirShare(BaseModel):
    heir_title: str
    relation: str  # stable machine-readable code: épouse, époux, père, mère, fils, fille
    share_fraction: str
    share_ratio: float
    net_amount_mad: float
    notes: Optional[str] = None


class InheritanceCalculationResult(BaseModel):
    is_valid: bool
    gross_assets: float
    debts: float
    net_estate: float
    problem_base: int  # Asl al-Mas'ala (e.g. 8, 12, 24); awl adjusts it
    case_type: str = Field(..., description="Localized case type: équitable/awl/radd or عدل/عول/رد")
    case_type_code: str = Field(..., description="Stable code: equitable, awl or radd")
    case_type_label: str = Field(..., description="Localized full label of the case type")
    heir_shares: List[HeirShare]
    legal_references: List[str]
    disclaimer: str
    language: str = "fr"
    validation_message: Optional[str] = None


# ---------------------------------------------------------------------------
# Internal representation
# ---------------------------------------------------------------------------


@dataclass
class _Heir:
    relation: str
    title_key: str
    fraction: Fraction
    fraction_label: str
    note_key: str
    weight: int = 0  # > 0 means this heir also receives the residue (ta'asib)
    index: int = 0
    is_spouse: bool = False
    extra_note: str = ""


def _localized_text(language: str) -> Dict[str, object]:
    return _TEXTS["ar" if str(language).lower().startswith("ar") else "fr"]


def _title(texts: Dict[str, object], heir: _Heir) -> str:
    template = str(texts["titles"][heir.title_key])  # type: ignore[index]
    return template.format(i=heir.index) if "{i}" in template else template


def _round_distribution(net_estate: float, ratios: List[Fraction]) -> List[float]:
    """Convert ratios into MAD amounts that add up exactly to ``net_estate``."""
    total_cents = int(round(net_estate * 100))
    if not ratios or total_cents == 0:
        return [0.0 for _ in ratios]

    exact = [Fraction(total_cents) * ratio for ratio in ratios]
    floors = [int(value) for value in exact]  # Fraction.__int__ truncates toward zero
    remainder = total_cents - sum(floors)
    order = sorted(
        range(len(ratios)),
        key=lambda idx: (exact[idx] - floors[idx], -idx),
        reverse=True,
    )
    for idx in order[:remainder]:
        floors[idx] += 1
    return [cents / 100 for cents in floors]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def calculate_inheritance(
    deceased_gender: str,  # "M" or "F"
    total_assets: float,
    debts: float = 0.0,
    num_wives_married: int = 0,
    num_wives_divorced: int = 0,
    num_sons: int = 0,
    num_daughters: int = 0,
    has_father: bool = False,
    has_mother: bool = False,
    has_surviving_husband: bool = False,
    language: str = "fr",
) -> InheritanceCalculationResult:
    """Compute inheritance shares under the Moroccan Family Code.

    ``has_surviving_husband`` is explicit and defaults to ``False``: a surviving
    husband is never assumed for a deceased woman. ``num_wives_divorced`` is
    accepted for API compatibility but a divorced wife is not a fard heir in
    this simplified engine.
    """
    lang = "ar" if str(language).lower().startswith("ar") else "fr"
    texts = _localized_text(lang)
    fractions = texts["fractions"]  # type: ignore[index]
    notes = texts["notes"]  # type: ignore[index]
    gender = "F" if str(deceased_gender).upper().startswith("F") else "M"
    num_sons = max(0, int(num_sons))
    num_daughters = max(0, int(num_daughters))
    num_wives_married = max(0, min(4, int(num_wives_married)))
    net_estate = max(0.0, float(total_assets) - float(debts))
    has_children = (num_sons + num_daughters) > 0

    def _empty_result(is_valid: bool, case_code: str = "equitable") -> InheritanceCalculationResult:
        return InheritanceCalculationResult(
            is_valid=is_valid,
            gross_assets=float(total_assets),
            debts=float(debts),
            net_estate=net_estate,
            problem_base=1,
            case_type=str(texts["case_types"][case_code]),  # type: ignore[index]
            case_type_code=case_code,
            case_type_label=str(texts["case_type_labels"][case_code]),  # type: ignore[index]
            heir_shares=[],
            legal_references=list(texts["references"]),  # type: ignore[arg-type]
            disclaimer=str(texts["disclaimer"]),
            language=lang,
            validation_message=None if is_valid else str(texts["invalid"]),
        )

    if net_estate <= 0:
        # No distributable estate: Σ parts is 0, therefore the result is invalid.
        return _empty_result(False)

    heirs: List[_Heir] = []

    # 1. Surviving spouse (Art. 340-342). The husband is NEVER added implicitly.
    if gender == "M":
        if num_wives_married > 0:
            fixed = Fraction(1, 8) if has_children else Fraction(1, 4)
            label = str(fractions["wife_1_8" if has_children else "wife_1_4"])
            if num_wives_married > 1:
                label += str(fractions["shared"]).format(n=num_wives_married)
            for index in range(1, num_wives_married + 1):
                heirs.append(
                    _Heir(
                        relation="épouse",
                        title_key="wife",
                        fraction=fixed / num_wives_married,
                        fraction_label=label,
                        note_key="wife",
                        index=index,
                        is_spouse=True,
                    )
                )
    elif has_surviving_husband:
        fixed = Fraction(1, 4) if has_children else Fraction(1, 2)
        heirs.append(
            _Heir(
                relation="époux",
                title_key="husband",
                fraction=fixed,
                fraction_label=str(fractions["husband_1_4" if has_children else "husband_1_2"]),
                note_key="husband",
                is_spouse=True,
            )
        )

    # 2. Father (Art. 344/349). With no male descendant he is a residuary heir
    #    and receives the whole remaining estate.
    if has_father:
        if num_sons > 0:
            heirs.append(
                _Heir(
                    relation="père",
                    title_key="father",
                    fraction=Fraction(1, 6),
                    fraction_label=str(fractions["father_1_6"]),
                    note_key="father_fard",
                )
            )
        elif num_daughters > 0:
            heirs.append(
                _Heir(
                    relation="père",
                    title_key="father",
                    fraction=Fraction(1, 6),
                    fraction_label=str(fractions["father_1_6_residue"]),
                    note_key="father_fard_daughters",
                    weight=1,
                )
            )
        else:
            heirs.append(
                _Heir(
                    relation="père",
                    title_key="father",
                    fraction=Fraction(0),
                    fraction_label=str(fractions["father_residue"]),
                    note_key="father_residue",
                    weight=1,
                )
            )

    # 3. Mother (Art. 343/347)
    if has_mother:
        mother_fixed = Fraction(1, 6) if has_children else Fraction(1, 3)
        heirs.append(
            _Heir(
                relation="mère",
                title_key="mother",
                fraction=mother_fixed,
                fraction_label=str(fractions["mother_1_6" if has_children else "mother_1_3"]),
                note_key="mother_1_6" if has_children else "mother_1_3",
            )
        )

    # 4. Children (Art. 351). Sons are residuary (2 units); daughters are
    #    residuary at 1 unit alongside sons, otherwise they hold a fard share.
    for index in range(1, num_sons + 1):
        heirs.append(
            _Heir(
                relation="fils",
                title_key="son",
                fraction=Fraction(0),
                fraction_label=str(fractions["son_residue"]),
                note_key="son_residue",
                weight=2,
                index=index,
            )
        )
    if num_sons == 0 and num_daughters > 0:
        daughter_fixed = Fraction(1, 2) if num_daughters == 1 else Fraction(2, 3)
        for index in range(1, num_daughters + 1):
            heirs.append(
                _Heir(
                    relation="fille",
                    title_key="daughter",
                    fraction=daughter_fixed / num_daughters,
                    fraction_label=str(fractions["daughter_1_2" if num_daughters == 1 else "daughter_2_3"]),
                    note_key="daughter_fard",
                    index=index,
                )
            )
    elif num_sons > 0:
        for index in range(1, num_daughters + 1):
            heirs.append(
                _Heir(
                    relation="fille",
                    title_key="daughter",
                    fraction=Fraction(0),
                    fraction_label=str(fractions["daughter_residue"]),
                    note_key="daughter_residue",
                    weight=1,
                    index=index,
                )
            )

    if not heirs:
        return _empty_result(False)

    fixed_sum = sum((heir.fraction for heir in heirs), Fraction(0))
    base = math.lcm(*[heir.fraction.denominator for heir in heirs if heir.fraction > 0])

    if fixed_sum > 1:
        # Awl: reduce every fixed share proportionally so that Σ = 1.
        for heir in heirs:
            heir.fraction /= fixed_sum
            heir.extra_note = str(notes["awl"])
        base = int(base * fixed_sum)
        case_code = "awl"
    else:
        residue = Fraction(1) - fixed_sum
        total_weight = sum(heir.weight for heir in heirs)
        if total_weight > 0 and residue > 0:
            # Ta'asib: distribute the residue among residuary heirs by weight.
            for heir in heirs:
                if heir.weight > 0:
                    heir.fraction += residue * Fraction(heir.weight, total_weight)
            case_code = "equitable"
        elif residue > 0:
            # Radd: return the residue to the fard heirs. In the Maliki-style
            # convention used here, spouses are excluded when other fard heirs
            # exist; if the spouse is the only heir, they receive the residue.
            eligible = [heir for heir in heirs if not heir.is_spouse]
            if not eligible:
                eligible = heirs
            eligible_sum = sum((heir.fraction for heir in eligible), Fraction(0))
            if eligible_sum > 0:
                for heir in eligible:
                    heir.fraction += residue * (heir.fraction / eligible_sum)
                    heir.extra_note = str(notes["radd"])
            case_code = "radd"
        else:
            case_code = "equitable"

    ratios = [heir.fraction for heir in heirs]
    total_ratio = sum(ratios, Fraction(0))
    is_valid = len(heirs) > 0 and total_ratio == 1
    amounts = _round_distribution(net_estate, ratios)

    shares = [
        HeirShare(
            heir_title=_title(texts, heir),
            relation=heir.relation,
            share_fraction=heir.fraction_label,
            share_ratio=float(heir.fraction),
            net_amount_mad=amount,
            notes=(
                f"{notes[heir.note_key]} — {heir.extra_note}"  # type: ignore[index]
                if heir.extra_note
                else str(notes[heir.note_key])  # type: ignore[index]
            ),
        )
        for heir, amount in zip(heirs, amounts)
    ]

    return InheritanceCalculationResult(
        is_valid=is_valid,
        gross_assets=float(total_assets),
        debts=float(debts),
        net_estate=net_estate,
        problem_base=base,
        case_type=str(texts["case_types"][case_code]),  # type: ignore[index]
        case_type_code=case_code,
        case_type_label=str(texts["case_type_labels"][case_code]),  # type: ignore[index]
        heir_shares=shares,
        legal_references=list(texts["references"]),  # type: ignore[arg-type]
        disclaimer=str(texts["disclaimer"]),
        language=lang,
        validation_message=None if is_valid else str(texts["invalid"]),
    )
