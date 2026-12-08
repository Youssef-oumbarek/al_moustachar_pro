import {useEffect, useRef, useState} from 'react';
import {Compass, X, ChevronRight} from 'lucide-react';
import {Language} from '../types';

const topics = [
  ['Créer mon compte','إنشاء حسابي','Depuis l’accueil, choisissez Créer un compte. Renseignez votre nom, votre e-mail et confirmez votre mot de passe. Votre espace Citoyen s’ouvre après validation.','من الصفحة الرئيسية اختر إنشاء حساب. أدخل اسمك وبريدك وأكّد كلمة المرور. بعد التسجيل يظهر فضاء المواطن.'],
  ['Déposer et suivre une requête','إيداع طلب وتتبعه','Connectez-vous, ouvrez E-Filing et complétez le formulaire. Après le dépôt, conservez la référence et ouvrez Suivi de dossier pour consulter les étapes enregistrées.','سجّل الدخول وافتح خدمة إيداع الطلبات وأكمل الاستمارة. احتفظ بالمرجع وافتح تتبع الملف للاطلاع على المراحل المسجلة.'],
  ['Utiliser le chat juridique','استخدام المستشار القانوني','Ouvrez Assistant juridique. Choisissez une suggestion ou saisissez votre question. Après la réponse, ouvrez Références citées pour lire les sources disponibles.','افتح المستشار القانوني واختر اقتراحاً أو اكتب سؤالك. بعد الإجابة افتح المراجع المذكورة للاطلاع على المصادر المتاحة.'],
  ['Analyser un document','تحليل وثيقة','Dans Audit Contrats, collez le texte ou sélectionnez un fichier puis lancez l’analyse. Consultez les sources et les éventuelles indications de revue humaine.','في تدقيق العقود ألصق النص أو اختر ملفاً ثم ابدأ التحليل. اطلع على المراجع وتنبيه المراجعة البشرية إن ظهر.'],
  ['Changer de langue','تغيير اللغة','Utilisez العربية ou FR dans la navigation. Le sens de lecture change avec la langue.','اختر العربية أو الفرنسية من قائمة التنقل. يتغير اتجاه القراءة مع اللغة.'],
];

export function UsageGuide({language}:{language:Language}) {
  const ar=language==='ar';
  const [open,setOpen]=useState(false);
  const [topic,setTopic]=useState<number|null>(null);
  const trigger=useRef<HTMLButtonElement>(null);
  const close=useRef<HTMLButtonElement>(null);
  useEffect(()=>{
    if (!open) return;
    close.current?.focus();
    const escape=(e:KeyboardEvent)=>{if(e.key==='Escape'){setOpen(false);trigger.current?.focus()}};
    window.addEventListener('keydown',escape);
    return ()=>window.removeEventListener('keydown',escape);
  },[open]);
  const title=ar?'دليل الاستخدام':'Guide d’utilisation';
  return <div className="usage-guide">
    {open && <section id="usage-panel" role="dialog" aria-labelledby="usage-title">
      <header><Compass/><h2 id="usage-title">{title}</h2><button ref={close} aria-label={ar?'إغلاق':'Fermer'} onClick={()=>{setOpen(false);trigger.current?.focus()}}><X/></button></header>
      <p>{ar?'ما الذي تريد إنجازه على المنصة؟':'Que souhaitez-vous faire sur la plateforme ?'}</p>
      {topics.map((row,i)=><div key={row[0]}><button className="usage-topic" aria-expanded={i===topic} onClick={()=>setTopic(topic===i?null:i)}>{row[ar?1:0]}<ChevronRight size={16}/></button>{i===topic && <p>{row[ar?3:2]}</p>}</div>)}
    </section>}
    <button ref={trigger} className="usage-launch" aria-expanded={open} aria-controls={open?'usage-panel':undefined} onClick={()=>setOpen(!open)}><Compass size={19}/>{ar?'مساعدة':'Aide'}</button>
  </div>;
}
