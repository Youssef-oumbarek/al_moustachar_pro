import React, { useState } from 'react';
import { Calculator, CheckCircle2, AlertCircle, BookOpen, User, Users, DollarSign, ArrowRight, Printer } from 'lucide-react';
import { InheritanceResult, Language } from '../types';
import { api } from '../services/api';

interface InheritanceCalculatorProps {
  language: Language;
}

export const InheritanceCalculator: React.FC<InheritanceCalculatorProps> = ({ language }) => {
  const isAr = language === 'ar';

  const [gender, setGender] = useState<'M' | 'F'>('M');
  const [totalAssets, setTotalAssets] = useState<number>(240000);
  const [debts, setDebts] = useState<number>(0);
  const [wivesMarried, setWivesMarried] = useState<number>(1);
  const [wivesDivorced, setWivesDivorced] = useState<number>(0);
  const [numSons, setNumSons] = useState<number>(2);
  const [numDaughters, setNumDaughters] = useState<number>(1);
  const [hasFather, setHasFather] = useState<boolean>(true);
  const [hasMother, setHasMother] = useState<boolean>(true);
  // A surviving husband is NEVER assumed: it must be explicitly declared.
  const [hasSurvivingHusband, setHasSurvivingHusband] = useState<boolean>(false);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<InheritanceResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleCalculate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.calculateInheritance({
        deceased_gender: gender,
        total_assets: Number(totalAssets),
        debts: Number(debts),
        num_wives_married: gender === 'M' ? Number(wivesMarried) : 0,
        num_wives_divorced: gender === 'M' ? Number(wivesDivorced) : 0,
        num_sons: Number(numSons),
        num_daughters: Number(numDaughters),
        has_father: hasFather,
        has_mother: hasMother,
        has_surviving_husband: gender === 'F' ? hasSurvivingHusband : false,
        language,
      });
      setResult(res);
    } catch {
      setError(
        isAr
          ? 'تعذر حساب الميراث. يرجى التحقق من البيانات والمحاولة مرة أخرى.'
          : 'Impossible de calculer la succession. Vérifiez les données et réessayez.',
      );
    } finally {
      setLoading(false);
    }
  };

  const handleExportPDF = () => {
    if (!result) return;
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      window.print();
      return;
    }
    const titleText = isAr ? 'فريضة الإرث الشرعية وتصفية التركة — المستشار' : "Fiche de Liquidation Successorale — AL-MOUSTACHAR";
    const dir = isAr ? 'rtl' : 'ltr';
    const dateStr = new Date().toLocaleDateString(isAr ? 'ar-MA' : 'fr-FR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });

    const rowsHtml = result.heir_shares.map(s => `
      <tr>
        <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; font-weight:bold;">${s.heir_title}</td>
        <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:center;">${s.share_fraction}</td>
        <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:center;">${(s.share_ratio * 100).toFixed(2)}%</td>
        <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; font-weight:bold; color:#047857; text-align:${isAr ? 'left' : 'right'};">${s.net_amount_mad.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} MAD</td>
        <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; font-size:12px; color:#64748b;">${s.notes || '-'}</td>
      </tr>
    `).join('');

    const refsHtml = result.legal_references.map(r => `<li style="margin-bottom:4px;">${r}</li>`).join('');

    printWindow.document.write(`
      <!DOCTYPE html>
      <html lang="${language}" dir="${dir}">
      <head>
        <meta charset="utf-8" />
        <title>${titleText}</title>
        <style>
          body {
            font-family: 'Amiri', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 35px;
            color: #0f172a;
            line-height: 1.6;
            direction: ${dir};
          }
          .header {
            border-bottom: 2px solid #0f172a;
            padding-bottom: 12px;
            margin-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
          }
          .kpi-container {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
            margin-bottom: 24px;
          }
          .kpi {
            background-color: #f8fafc;
            border: 1px solid #cbd5e1;
            padding: 12px 16px;
            border-radius: 8px;
          }
          .kpi-label { font-size: 11px; color: #64748b; text-transform: uppercase; font-weight: bold; }
          .kpi-val { font-size: 20px; font-weight: 800; color: #0f172a; margin-top: 4px; }
          table { width: 100%; border-collapse: collapse; margin-bottom: 24px; font-size: 13px; }
          th { background: #f1f5f9; padding: 10px 12px; border-bottom: 2px solid #cbd5e1; text-align: ${isAr ? 'right' : 'left'}; }
          .footer { margin-top: 28px; padding-top: 14px; border-top: 1px dashed #94a3b8; font-size: 11px; color: #64748b; text-align: center; }
          @media print { body { margin: 15px; } .no-print { display: none; } }
        </style>
      </head>
      <body>
        <div class="header">
          <div>
            <h1 style="margin:0; font-size:20px; color:#0f172a;">${titleText}</h1>
            <p style="margin:4px 0 0; font-size:12px; color:#64748b;">${dateStr} • ${isAr ? 'الكتاب السادس من مدونة الأسرة' : 'Livre VI du Code de la Famille'}</p>
          </div>
          <div style="font-size:13px; font-weight:bold; background:#eff6ff; padding:6px 14px; border-radius:999px; border:1px solid #bfdbfe; color:#1e40af;">
            ${result.case_type_label}
          </div>
        </div>
        <div class="kpi-container">
          <div class="kpi">
            <div class="kpi-label">${isAr ? 'أصل المسألة' : 'Base du Problème'}</div>
            <div class="kpi-val">${result.problem_base}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">${isAr ? 'صافي التركة' : 'Net de la Succession'}</div>
            <div class="kpi-val" style="color:#047857;">${result.net_estate.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} MAD</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">${isAr ? 'عدد المستحقين' : "Nombre d'Héritiers"}</div>
            <div class="kpi-val">${result.heir_shares.length}</div>
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>${isAr ? 'الوارث' : 'Héritier'}</th>
              <th style="text-align:center;">${isAr ? 'الفريضة / الصفة' : 'Part'}</th>
              <th style="text-align:center;">${isAr ? 'النسبة' : 'Quote-part'}</th>
              <th style="text-align:${isAr ? 'left' : 'right'};">${isAr ? 'المبلغ المستحق (درهم)' : 'Montant Net (MAD)'}</th>
              <th>${isAr ? 'ملاحظات' : 'Remarques'}</th>
            </tr>
          </thead>
          <tbody>
            ${rowsHtml}
          </tbody>
        </table>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:12px; font-size:12px; margin-bottom:16px;">
          <strong>${isAr ? 'المراجع القانونية (مدونة الأسرة):' : 'Fondements Légaux (Moudawana):'}</strong>
          <ul style="margin:6px 0 0; padding-left:${isAr ? '0' : '20px'}; padding-right:${isAr ? '20px' : '0'};">
            ${refsHtml}
          </ul>
        </div>
        <div class="footer">
          المستشار (AL-MOUSTACHAR) — حساب الفرائض وتصفية التركات بالاعتماد على خوارزميات حسابية قطعية ومطابقة للفقه المالكي
        </div>
        <script>
          window.onload = function() { window.print(); }
        </script>
      </body>
      </html>
    `);
    printWindow.document.close();
  };

  return (
    <div style={{
      maxWidth: 1040,
      margin: '24px auto',
      padding: '0 16px',
    }}>
      <div style={{
        backgroundColor: '#ffffff',
        borderRadius: 12,
        border: '1px solid var(--border-subtle)',
        boxShadow: '0 4px 16px rgba(0,0,0,0.04)',
        padding: 32,
      }}>
        {/* Title */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          borderBottom: '2px solid var(--border-subtle)',
          paddingBottom: 16,
          marginBottom: 24,
        }}>
          <div style={{
            backgroundColor: 'var(--legal-gold)',
            color: '#fff',
            padding: 10,
            borderRadius: 8,
          }}>
            <Calculator size={26} />
          </div>
          <div>
            <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)' }}>
              {isAr ? 'حساب الميراث والتركات الشرعية' : 'Calculateur de Succession & Héritage (Moudawana)'}
            </h2>
            <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 2 }}>
              {isAr
                ? 'مُطابق لأحكام الكتاب السادس من مدونة الأسرة المغربية (المذهب المالكي)'
                : 'Conforme au Livre VI du Code de la Famille Marocain (Jurisprudence Malékite)'}
            </p>
          </div>
        </div>

        {/* Inputs Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
          gap: 24,
          marginBottom: 28,
        }}>
          {/* Section 1: Défunt & Actifs */}
          <div style={{
            backgroundColor: '#f8fafc',
            padding: 20,
            borderRadius: 8,
            border: '1px solid #e2e8f0',
          }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 14, color: 'var(--primary-accent)', display: 'flex', alignItems: 'center', gap: 6 }}>
              <User size={16} />
              <span>{isAr ? '1. بيانات المتوفى والتركة' : '1. Défunt & Actif Successoral'}</span>
            </h3>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                {isAr ? 'جنس المتوفى :' : 'Sexe du défunt :'}
              </label>
              <div style={{ display: 'flex', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setGender('M')}
                  style={{
                    flex: 1,
                    padding: '8px 12px',
                    borderRadius: 6,
                    fontSize: 13,
                    fontWeight: 600,
                    backgroundColor: gender === 'M' ? 'var(--primary-navy)' : '#ffffff',
                    color: gender === 'M' ? '#ffffff' : 'var(--text-primary)',
                    border: '1px solid #cbd5e1',
                  }}
                >
                  {isAr ? 'رجل (متوفى)' : 'Homme (Défunt)'}
                </button>
                <button
                  type="button"
                  onClick={() => setGender('F')}
                  style={{
                    flex: 1,
                    padding: '8px 12px',
                    borderRadius: 6,
                    fontSize: 13,
                    fontWeight: 600,
                    backgroundColor: gender === 'F' ? 'var(--primary-navy)' : '#ffffff',
                    color: gender === 'F' ? '#ffffff' : 'var(--text-primary)',
                    border: '1px solid #cbd5e1',
                  }}
                >
                  {isAr ? 'امرأة (متوفاة)' : 'Femme (Défunte)'}
                </button>
              </div>
            </div>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                {isAr ? 'مجموع التركة الإجمالية (درهم) :' : 'Actifs bruts de la succession (MAD) :'}
              </label>
              <input
                type="number"
                min="0"
                value={totalAssets}
                onChange={(e) => setTotalAssets(Number(e.target.value))}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: 14,
                }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                {isAr ? 'الديون وتكاليف التجهيز (المادة 322) :' : 'Dettes et charges prioritaires (Art. 322) :'}
              </label>
              <input
                type="number"
                min="0"
                value={debts}
                onChange={(e) => setDebts(Number(e.target.value))}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: 14,
                }}
              />
            </div>
          </div>

          {/* Section 2: Conjoints & Enfants */}
          <div style={{
            backgroundColor: '#f8fafc',
            padding: 20,
            borderRadius: 8,
            border: '1px solid #e2e8f0',
          }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 14, color: 'var(--primary-accent)', display: 'flex', alignItems: 'center', gap: 6 }}>
              <Users size={16} />
              <span>{isAr ? '2. الزوجات والأبناء' : '2. Conjoint(s) & Enfants'}</span>
            </h3>

            {gender === 'M' && (
              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                  {isAr ? 'عدد الزوجات على قيد الحياة (الشرع حد أقصى 4) :' : "Nombre d'épouses survivantes (max 4) :"}
                </label>
                <input
                  type="number"
                  min="0"
                  max="4"
                  value={wivesMarried}
                  onChange={(e) => setWivesMarried(Number(e.target.value))}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 14,
                  }}
                />
              </div>
            )}

            {gender === 'F' && (
              <label style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                fontSize: 13,
                cursor: 'pointer',
                marginBottom: 14,
              }}>
                <input
                  type="checkbox"
                  checked={hasSurvivingHusband}
                  onChange={(e) => setHasSurvivingHusband(e.target.checked)}
                  style={{ width: 16, height: 16 }}
                />
                <span>
                  {isAr
                    ? 'الزوج على قيد الحياة (يُضاف فقط إذا صُرّح به)'
                    : 'Époux survivant déclaré (ajouté uniquement si coché)'}
                </span>
              </label>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                  {isAr ? 'عدد الأبناء (ذكور) :' : 'Fils vivants :'}
                </label>
                <input
                  type="number"
                  min="0"
                  value={numSons}
                  onChange={(e) => setNumSons(Number(e.target.value))}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 14,
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                  {isAr ? 'عدد البنات (إناث) :' : 'Filles vivantes :'}
                </label>
                <input
                  type="number"
                  min="0"
                  value={numDaughters}
                  onChange={(e) => setNumDaughters(Number(e.target.value))}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 14,
                  }}
                />
              </div>
            </div>
          </div>

          {/* Section 3: Parents */}
          <div style={{
            backgroundColor: '#f8fafc',
            padding: 20,
            borderRadius: 8,
            border: '1px solid #e2e8f0',
          }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 14, color: 'var(--primary-accent)' }}>
              {isAr ? '3. الوالدان' : '3. Ascendants'}
            </h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={hasFather}
                  onChange={(e) => setHasFather(e.target.checked)}
                  style={{ width: 16, height: 16 }}
                />
                <span>{isAr ? 'الأب على قيد الحياة (السدس فرضاً)' : 'Le Père est vivant (1/6 Fard)'}</span>
              </label>

              <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={hasMother}
                  onChange={(e) => setHasMother(e.target.checked)}
                  style={{ width: 16, height: 16 }}
                />
                <span>{isAr ? 'الأم على قيد الحياة (السدس فرضاً)' : 'La Mère est vivante (1/6 Fard)'}</span>
              </label>
            </div>
          </div>
        </div>

        {/* Calculate Button */}
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 28 }}>
          <button
            onClick={handleCalculate}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              backgroundColor: 'var(--primary-navy)',
              color: '#ffffff',
              padding: '12px 32px',
              borderRadius: 8,
              fontSize: 15,
              fontWeight: 700,
              boxShadow: '0 4px 12px rgba(15,23,42,0.2)',
              cursor: loading ? 'not-allowed' : 'pointer',
            }}
          >
            <span>{isAr ? 'حساب التوزيع الشرعي والأنصبة' : 'Calculer la Répartition et les Parts'}</span>
            <ArrowRight size={18} />
          </button>
        </div>

        {error && (
          <div style={{
            backgroundColor: '#fee2e2',
            color: '#b91c1c',
            padding: '12px 16px',
            borderRadius: 8,
            marginBottom: 20,
            fontSize: 13,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        {/* Results Dashboard */}
        {result && (
          <div className="animate-fade-in" style={{
            borderTop: '2px solid var(--border-subtle)',
            paddingTop: 24,
          }}>
            {!result.is_valid && (
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                backgroundColor: '#fef2f2',
                border: '1px solid #fecaca',
                color: '#b91c1c',
                padding: '10px 14px',
                borderRadius: 8,
                marginBottom: 18,
                fontSize: 13,
              }}>
                <AlertCircle size={16} />
                <span>{result.validation_message || (isAr
                  ? 'توزيع غير صالح: مجموع الأنصبة لا يساوي ١.'
                  : 'Répartition invalide : la somme des parts ne vaut pas 1.')}</span>
              </div>
            )}

            {/* Header Cards */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: 16,
              marginBottom: 24,
            }}>
              <div style={{
                backgroundColor: '#eff6ff',
                padding: 16,
                borderRadius: 8,
                border: '1px solid #bfdbfe',
              }}>
                <span style={{ fontSize: 11, color: '#1e40af', fontWeight: 600, textTransform: 'uppercase' }}>
                  {isAr ? 'أصل المسألة (Base)' : 'Base du Problème'}
                </span>
                <div style={{ fontSize: 24, fontWeight: 800, color: '#1e3a8a', marginTop: 4 }}>
                  {result.problem_base}
                </div>
              </div>

              <div style={{
                backgroundColor: '#ecfdf5',
                padding: 16,
                borderRadius: 8,
                border: '1px solid #a7f3d0',
              }}>
                <span style={{ fontSize: 11, color: '#065f46', fontWeight: 600, textTransform: 'uppercase' }}>
                  {isAr ? 'صافي التركة القابلة للتوزيع' : 'Net Successoral à Partager'}
                </span>
                <div style={{ fontSize: 24, fontWeight: 800, color: '#047857', marginTop: 4 }}>
                  {result.net_estate.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} MAD
                </div>
              </div>

              <div style={{
                backgroundColor: '#fffbeb',
                padding: 16,
                borderRadius: 8,
                border: '1px solid #fde68a',
              }}>
                <span style={{ fontSize: 11, color: '#92400e', fontWeight: 600, textTransform: 'uppercase' }}>
                  {isAr ? 'نوع المسألة' : 'Type de Succession'}
                </span>
                <div style={{ fontSize: 20, fontWeight: 700, color: '#b45309', marginTop: 6, textTransform: 'capitalize' }}>
                  {result.case_type_label}
                </div>
              </div>
            </div>

            {/* Shares Table */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: 12,
              flexWrap: 'wrap',
              gap: 12,
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, margin: 0, color: 'var(--primary-navy)' }}>
                {isAr ? 'جدول الأنصبة الشرعية والمبالغ المستحقة' : 'Tableau de Répartition des Parts et Quotes-parts'}
              </h3>
              <button
                onClick={handleExportPDF}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  backgroundColor: '#ffffff',
                  border: '1px solid #cbd5e1',
                  borderRadius: 6,
                  padding: '6px 14px',
                  fontSize: 12,
                  fontWeight: 600,
                  color: 'var(--primary-navy)',
                  cursor: 'pointer',
                  boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                }}
                title={isAr ? 'طباعة فريضة الإرث / حفظ PDF' : 'Imprimer ou Télécharger la Fiche Successorale (PDF)'}
              >
                <Printer size={15} color="var(--primary-accent)" />
                <span>{isAr ? 'طباعة / تصدير فريضة الإرث PDF' : 'Exporter la Fiche en PDF'}</span>
              </button>
            </div>
            <div style={{ overflowX: 'auto', marginBottom: 20 }}>
              <table style={{
                width: '100%',
                borderCollapse: 'collapse',
                fontSize: 13,
                textAlign: isAr ? 'right' : 'left',
              }}>
                <thead>
                  <tr style={{ backgroundColor: '#f1f5f9', borderBottom: '2px solid #cbd5e1' }}>
                    <th style={{ padding: '10px 14px' }}>{isAr ? 'الوارث' : 'Héritier'}</th>
                    <th style={{ padding: '10px 14px' }}>{isAr ? 'الصفة الشرعية' : 'Part Légale'}</th>
                    <th style={{ padding: '10px 14px' }}>{isAr ? 'النسبة المئوية' : 'Quote-part'}</th>
                    <th style={{ padding: '10px 14px' }}>{isAr ? 'المبلغ الصافي (درهم)' : 'Montant Net (MAD)'}</th>
                    <th style={{ padding: '10px 14px' }}>{isAr ? 'الملاحظات' : 'Remarques'}</th>
                  </tr>
                </thead>
                <tbody>
                  {result.heir_shares.map((share, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid #e2e8f0' }}>
                      <td style={{ padding: '10px 14px', fontWeight: 600 }}>{share.heir_title}</td>
                      <td style={{ padding: '10px 14px' }}>
                        <span style={{
                          backgroundColor: '#e0f2fe',
                          color: '#0369a1',
                          padding: '2px 8px',
                          borderRadius: 4,
                          fontWeight: 700,
                        }}>
                          {share.share_fraction}
                        </span>
                      </td>
                      <td style={{ padding: '10px 14px' }}>{(share.share_ratio * 100).toFixed(2)}%</td>
                      <td style={{ padding: '10px 14px', fontWeight: 700, color: 'var(--legal-emerald)' }}>
                        {share.net_amount_mad.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} MAD
                      </td>
                      <td style={{ padding: '10px 14px', fontSize: 12, color: 'var(--text-muted)' }}>
                        {share.notes || '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Legal References */}
            <div style={{
              backgroundColor: '#f8fafc',
              padding: 16,
              borderRadius: 8,
              border: '1px solid #e2e8f0',
              marginBottom: 16,
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13, marginBottom: 8, color: 'var(--primary-navy)' }}>
                <BookOpen size={16} color="var(--legal-gold)" />
                <span>{isAr ? 'السند القانوني (مدونة الأسرة)' : 'Fondement Légal (Code de la Famille Marocain)'}</span>
              </div>
              <ul style={{ paddingLeft: isAr ? 0 : 20, paddingRight: isAr ? 20 : 0, fontSize: 12, color: '#334155' }}>
                {result.legal_references.map((ref, idx) => (
                  <li key={idx} style={{ marginBottom: 4 }}>{ref}</li>
                ))}
              </ul>
            </div>

            {/* Disclaimer */}
            <p style={{ fontSize: 11, color: 'var(--text-muted)', fontStyle: 'italic', textAlign: 'center' }}>
              {result.disclaimer}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
