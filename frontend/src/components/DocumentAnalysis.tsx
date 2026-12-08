import React, { useState } from 'react';
import { FileText, Upload, AlertTriangle, CheckCircle, ShieldAlert, Sparkles, FileCheck, Printer } from 'lucide-react';
import { DocumentAnalysisReport, Language } from '../types';
import { api } from '../services/api';

interface DocumentAnalysisProps {
  language: Language;
  onCompleted?: () => void;
}

export const DocumentAnalysis: React.FC<DocumentAnalysisProps> = ({ language, onCompleted }) => {
  const isAr = language === 'ar';

  const defaultSampleContract = (
    "CONTRAT DE BAIL COMMERCIAL\n" +
    "Entre les soussignés:\n" +
    "1. Société IMMO-RABAT SARL, représentée par M. Hassan Tazi (Bailleur)\n" +
    "2. Société TECH-SOLUTIONS SARL, représentée par M. Youssef Alami (Preneur)\n" +
    "Objet: Location d'un local commercial sis au 12, Bd Zerktouni, Casablanca pour une durée de 3 ans.\n" +
    "Loyer mensuel: 15.000 MAD payable d'avance le 1er de chaque mois.\n" +
    "Dépôt de garantie: 3 mois de loyer (45.000 MAD).\n" +
    "Clause résolutoire: En cas de non-paiement d'une seule échéance 15 jours après sommation, le bail est résilié de plein droit.\n" +
    "Droit applicable: Loi n° 49-16 relative aux baux d'immeubles à usage commercial, industriel ou artisanal au Maroc."
  );

  const [docText, setDocText] = useState(defaultSampleContract);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<DocumentAnalysisReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async () => {
    if (!docText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeDocumentText(docText, language, 'Contrat Soumis');
      setReport(res);
      if(res.status==='completed') onCompleted?.();
    } catch {
      setError(
        isAr
          ? 'تعذر تحليل الوثيقة. يرجى المحاولة مرة أخرى.'
          : "Impossible d'analyser le document. Veuillez réessayer.",
      );
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setLoading(true);
    setError(null);
    try {
      const res = await api.uploadDocument(file, language);
      setReport(res);
      if(res.status==='completed') onCompleted?.();
    } catch {
      setError(
        isAr
          ? 'تعذر تحميل الملف. يرجى المحاولة مرة أخرى.'
          : 'Impossible de téléverser le fichier. Veuillez réessayer.',
      );
    } finally {
      setLoading(false);
    }
  };

  const handleExportPDF = () => {
    if (!report) return;
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      window.print();
      return;
    }
    const titleText = isAr ? 'تقرير التدقيق والمراجعة القانونية — المستشار' : "Rapport d'Audit Juridique — AL-MOUSTACHAR";
    const dir = isAr ? 'rtl' : 'ltr';
    const dateStr = new Date().toLocaleDateString(isAr ? 'ar-MA' : 'fr-FR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
    const sourcesHtml = report.sources && report.sources.length > 0
      ? `<div style="margin-top:18px; font-size:12px; color:#475569; padding: 10px; background:#f1f5f9; border-radius:6px;"><strong>${isAr ? 'المراجع القانونية المعتمدة:' : 'Sources Juridiques Officielles :'}</strong> ${report.sources.join(' • ')}</div>`
      : '';

    printWindow.document.write(`
      <!DOCTYPE html>
      <html lang="${language}" dir="${dir}">
      <head>
        <meta charset="utf-8" />
        <title>${titleText}</title>
        <style>
          body {
            font-family: 'Amiri', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 40px;
            color: #0f172a;
            line-height: 1.8;
            direction: ${dir};
          }
          .header {
            border-bottom: 2px solid #0f172a;
            padding-bottom: 14px;
            margin-bottom: 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
          }
          .badge {
            display: inline-block;
            background-color: #ecfdf5;
            color: #059669;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: bold;
            border: 1px solid #10b981;
          }
          .content {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 24px;
            border-radius: 8px;
            white-space: pre-wrap;
            font-size: 14px;
          }
          .footer {
            margin-top: 32px;
            padding-top: 16px;
            border-top: 1px dashed #94a3b8;
            font-size: 11px;
            color: #64748b;
            text-align: center;
          }
          @media print {
            body { margin: 20px; }
            .no-print { display: none; }
          }
        </style>
      </head>
      <body>
        <div class="header">
          <div>
            <h1 style="margin:0; font-size:22px; color:#0f172a;">${titleText}</h1>
            <p style="margin:4px 0 0; font-size:13px; color:#64748b;">${report.filename} • ${dateStr}</p>
          </div>
          <div class="badge">${(report.confidence * 100).toFixed(0)}% ${isAr ? 'موثوقية وتدقيق' : 'Fiabilité'}</div>
        </div>
        <div class="content">${report.analysis}</div>
        ${sourcesHtml}
        <div class="footer">
          المستشار (AL-MOUSTACHAR) — المنصة الذكية للمساعدة القانونية ومطابقة العقود وفق التشريع المغربي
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
            <FileText size={26} />
          </div>
          <div>
            <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)' }}>
              {isAr ? 'تحليل العقود والوثائق القانونية' : 'Analyse & Audit Documentaire Juridique'}
            </h2>
            <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 2 }}>
              {isAr
                ? 'استخراج الالتزامات والشروط والمخاطر وفق القانون المغربي (قانون الالتزامات والعقود D.O.C)'
                : 'Identification des clauses clés et risques selon le Dahir des Obligations et Contrats (D.O.C)'}
            </p>
          </div>
        </div>

        {/* Upload Zone */}
        <div style={{
          border: '2px dashed #cbd5e1',
          borderRadius: 8,
          padding: 24,
          textAlign: 'center',
          backgroundColor: '#f8fafc',
          marginBottom: 20,
        }}>
          <Upload size={32} color="var(--primary-accent)" style={{ margin: '0 auto 8px' }} />
          <p style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 4 }}>
            {isAr ? 'اسحب ملف PDF أو صورة العقد هنا، أو اضغط للتحميل' : 'Déposez un contrat PDF ou une image scannée, ou parcourez vos fichiers'}
          </p>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            PDF, PNG, JPG (Max 10 Mo)
          </span>
          <div style={{ marginTop: 12 }}>
            <label style={{
              display: 'inline-block',
              backgroundColor: 'var(--primary-navy)',
              color: '#fff',
              padding: '8px 18px',
              borderRadius: 6,
              fontSize: 13,
              fontWeight: 600,
              cursor: 'pointer',
            }}>
              {isAr ? 'اختيار ملف' : 'Sélectionner un fichier'}
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.txt"
                onChange={handleFileUpload}
                style={{ display: 'none' }}
              />
            </label>
          </div>
        </div>

        {/* Text Area Input */}
        <div style={{ marginBottom: 20 }}>
          <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
            {isAr ? 'أو قم بلصق نص العقد / الوثيقة مباشرة :' : 'Ou collez directement le texte de votre acte juridique :'}
          </label>
          <textarea
            value={docText}
            onChange={(e) => setDocText(e.target.value)}
            rows={8}
            style={{
              width: '100%',
              padding: 14,
              borderRadius: 8,
              border: '1px solid #cbd5e1',
              fontSize: 13,
              lineHeight: 1.6,
              fontFamily: 'monospace',
            }}
          />
        </div>

        {/* Action Button */}
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 24 }}>
          <button
            onClick={handleAnalyze}
            disabled={loading || !docText.trim()}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              backgroundColor: 'var(--primary-navy)',
              color: '#ffffff',
              padding: '12px 30px',
              borderRadius: 8,
              fontSize: 14,
              fontWeight: 700,
              boxShadow: '0 4px 12px rgba(15,23,42,0.15)',
              cursor: loading ? 'not-allowed' : 'pointer',
            }}
          >
            <Sparkles size={16} color="#f59e0b" />
            <span>{loading ? (isAr ? 'جاري التحليل واستخراج البنود...' : 'Audit en cours...') : (isAr ? 'بدء الفحص والتدقيق القانوني' : 'Lancer l’Audit Documentaire')}</span>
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
          }}>
            {error}
          </div>
        )}

        {/* Report Output */}
        {report && (
          <div className="animate-fade-in" style={{
            borderTop: '2px solid var(--border-subtle)',
            paddingTop: 24,
          }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: 16,
              flexWrap: 'wrap',
              gap: 12,
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary-navy)', display: 'flex', alignItems: 'center', gap: 8 }}>
                <FileCheck size={18} color="var(--legal-emerald)" />
                <span>{isAr ? 'تقرير التدقيق والمراجعة القانونية' : "Rapport d'Audit et de Conformité"}</span>
              </h3>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <button
                  onClick={handleExportPDF}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6,
                    backgroundColor: '#ffffff',
                    border: '1px solid #cbd5e1',
                    borderRadius: 6,
                    padding: '6px 12px',
                    fontSize: 12,
                    fontWeight: 600,
                    color: 'var(--primary-navy)',
                    cursor: 'pointer',
                    boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                  }}
                  title={isAr ? 'طباعة / حفظ كملف PDF' : 'Imprimer ou Enregistrer en PDF'}
                >
                  <Printer size={15} color="var(--primary-accent)" />
                  <span>{isAr ? 'طباعة / تصدير PDF' : 'Exporter en PDF'}</span>
                </button>
                <span style={{
                  backgroundColor: '#ecfdf5',
                  color: '#059669',
                  fontSize: 12,
                  fontWeight: 600,
                  padding: '4px 10px',
                  borderRadius: 12,
                }}>
                  {(report.confidence * 100).toFixed(0)}% {isAr ? 'ثقة' : 'confiance'}
                </span>
              </div>
            </div>

            <div style={{
              backgroundColor: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: 8,
              padding: 20,
              fontSize: 14,
              lineHeight: 1.8,
              whiteSpace: 'pre-wrap',
            }}>
              {(report.status==='degraded' || report.requires_human_review) && <p className="review-note">{report.status==='degraded' ? (isAr?'تعذر استكمال التحليل':'Analyse incomplète') : (isAr?'مراجعة بشرية مطلوبة':'Revue humaine requise')}</p>}
              {report.analysis}
              {!!report.sources?.length && <aside><strong>{isAr?'المراجع المذكورة':'Sources citées'}</strong><ul>{report.sources.map((s,i)=><li key={i}>{s}</li>)}</ul></aside>}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
