import {HeroArt} from './HeroArt';
import {useEffect, useState} from 'react';
import {Scale, BookOpen, Files, Landmark, Handshake, ArrowUpRight, Layers, ShieldCheck} from 'lucide-react';
import {Language} from '../types';

interface Props { language: Language; toggle: () => void; auth: (register: boolean) => void; open: (tab: string) => void }
export function Landing({language,toggle,auth,open}: Props) {
  const [profile,setProfile] = useState(0);
  const t = (fr:string,ar:string) => language==='ar'?ar:fr;
  const [slide,setSlide] = useState(0);
  const [paused,setPaused] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  useEffect(() => {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => { if (motion.matches) setPaused(true); };
    motion.addEventListener('change',update);
    return () => motion.removeEventListener('change',update);
  }, []);
  const titles = [t('Le droit marocain, à votre portée.','القانون المغربي في متناولك.'),t('Explorez le droit avec AL-MOUSTACHAR AI.','استكشف القانون مع المستشار الذكي.'),t('Un accès au droit pour chacun.','ولوج إلى القانون للجميع.')];
  const descriptions = [t('Consultez la Moudawana, explorez le droit commercial et préparez vos démarches dans un même espace.','استشر مدونة الأسرة والقانون التجاري وأنجز إجراءاتك في فضاء واحد.'),t('Posez une question et parcourez les références citées par votre assistant juridique.','اطرح سؤالاً واطلع على المراجع التي يذكرها المستشار القانوني.'),t('Préparez et suivez vos demandes en français ou en arabe.','أعد طلباتك وتتبعها بالعربية أو الفرنسية.')];
  const services = [
    ['chat',t('Assistant juridique','المستشار القانوني'),t('Interrogez la Moudawana et consultez les références citées.','اسأل عن مدونة الأسرة واطلع على المراجع المذكورة.')],
    ['document',t('Audit de contrat','تدقيق العقود'),t('Examinez une clause de bail commercial au regard de la loi 49-16.','راجع بنود الكراء التجاري في ضوء القانون 49.16.')],
    ['efiling',t('Dépôt de requête','إيداع الطلبات'),t('Préparez votre demande et suivez son traitement.','أعد طلبك وتتبع مراحل معالجته.')],
    ['mediation',t('Médiation amiable','الوساطة الودية'),t('Consignez les concessions et suivez votre accord.','دوّن التنازلات وتتبع اتفاق الصلح.')]
  ];
  const icons = [BookOpen,Files,Landmark,Handshake];
  const links = [['services',t('Services','الخدمات')],['steps',t('Comment ça marche','طريقة الاستخدام')],['security',t('Sécurité & conformité','الأمن والامتثال')],['faq',t('FAQ','أسئلة شائعة')]];
  const profiles=[t('Citoyen','مواطن'),t('Avocat / Juriste','محامٍ / قانوني'),t('Administrateur','مسؤول')];
  return <div className="portal"><header className="public-nav"><a href="#top" className="wordmark"><Scale/> AL-MOUSTACHAR</a><nav>{links.map(([id,label])=><a key={id} href={'#'+id}>{label}</a>)}</nav><button onClick={toggle}>{t('العربية','Français')}</button><button onClick={()=>auth(false)}>{t('Se connecter','تسجيل الدخول')}</button><button className="solid" onClick={()=>auth(true)}>{t('Créer un compte','إنشاء حساب')}</button></header>
  <main id="top"><section className="hero hero-slider" aria-label={t('Présentation de la plateforme','التعريف بالمنصة')}><div className="hero-copy"><small>{t('PORTAIL JURIDIQUE MAROCAIN','بوابة القانون المغربي')}</small><div key={slide} className="slide-copy"><h1>{titles[slide]}</h1><p>{descriptions[slide]}</p></div><button className="solid" onClick={()=>open('efiling')}>{t('Démarrer une démarche E-Filing','ابدأ إيداع طلب')}</button> <button onClick={()=>open('chat')}>{t('Consulter l’assistant juridique','استشر المساعد القانوني')}</button></div>
  <div className="hero-art" aria-hidden="true">{titles.map((_,i)=><div key={i} className={i===slide?'shown':''}><HeroArt slide={i}/></div>)}</div>
  <div className="slider-controls">{titles.map((title,i)=><button type="button" key={i} aria-label={title} aria-pressed={slide===i} onClick={()=>setSlide(i)}><span>{slide===i && <i style={{animationPlayState:paused?'paused':'running'}} onAnimationEnd={()=>setSlide((i+1)%titles.length)}/>}</span></button>)}<button type="button" className="slider-play" aria-label={paused?t('Lire le diaporama','تشغيل العرض'):t('Suspendre le diaporama','إيقاف العرض مؤقتاً')} onClick={()=>setPaused(!paused)}>{paused?'▶':'Ⅱ'}</button></div></section><nav className="service-shortcuts" aria-label={t('Accès directs','روابط مباشرة')}>{[['case_tracking',t('Suivi de dossier','تتبع الملف')],['inheritance',t('Calcul de succession','حساب الإرث')],services[1]].map(([id,name])=><button key={id} onClick={()=>open(id)}><Layers size={18}/>{name}<ArrowUpRight size={16}/></button>)}</nav>
  <section id="security" className="trust"><ShieldCheck/>{t('Sources du droit marocain','مصادر القانون المغربي')} <span>{t('Accès selon le rôle','ولوج حسب الصفة')}</span><span>{t('4 services phares','٤ خدمات رئيسية')}</span><span>{t('Portail en ligne 24 h/24','بوابة إلكترونية على مدار الساعة')}</span></section>
  <section id="services"><h2>{t('Quelle démarche souhaitez-vous réaliser ?','ما الإجراء الذي ترغب في إنجازه؟')}</h2><div className="services">{services.map(([id,label,desc],i)=>{const Icon=icons[i];return <button key={id} onClick={()=>open(id)}><Icon/><h3>{label}</h3><p>{desc}</p><ArrowUpRight size={18}/></button>})}</div></section>
  <section className="profiles"><h2>{t('Un espace pour chaque profil','فضاء لكل مستخدم')}</h2>{profiles.map((name,i)=><button key={i} aria-pressed={profile===i} onClick={()=>setProfile(i)}>{name}</button>)}<p>{[t('Retrouvez vos demandes, vos accords et leur historique.','اطلع على طلباتك واتفاقاتك وسجلها.'),t('Prenez en charge les dossiers éligibles et examinez les réponses à valider.','تكفل بالملفات المتاحة وراجع الإجابات.'),t('Supervisez les statuts et affectez les dossiers aux juristes.','أشرف على الحالات وأسند الملفات للقانونيين.')][profile]}</p></section>
  <section id="steps"><h2>{t('Comment ça marche','كيف تعمل المنصة؟')}</h2><ol>{[t('Choisissez votre service','اختر خدمتك'),t('Renseignez votre demande','أدخل بيانات طلبك'),t('Consultez le résultat ou suivez votre dossier','اطلع على النتيجة أو تتبع ملفك')].map(s=><li key={s}>{s}</li>)}</ol></section>
  <section id="faq"><h2>{t('Questions fréquentes','أسئلة شائعة')}</h2><details><summary>{t('Qui peut consulter mon dossier ?','من يمكنه الاطلاع على ملفي؟')}</summary><p>{t('Vous, les juristes habilités selon l’affectation et les administrateurs.','أنت والقانونيون المخولون حسب الإسناد والمسؤولون.')}</p></details><details><summary>{t('Comment vérifier une réponse juridique ?','كيف أتحقق من إجابة قانونية؟')}</summary><p>{t('Consultez les articles cités. Si une source manque, demandez une revue humaine.','راجع المواد المذكورة واطلب مراجعة بشرية عند غياب المصدر.')}</p></details></section></main>
  <footer><strong>AL-MOUSTACHAR · المستشار</strong><h3>{t('Mentions légales','معلومات قانونية')}</h3><p>{t('Projet de formation. Les réponses de l’IA sont informatives. Pour un avis personnalisé, consultez un professionnel.','مشروع تكويني. إجابات الذكاء الاصطناعي للإرشاد. استشر مختصاً للحصول على رأي شخصي.')}</p>{links.map(([id,s])=><a key={id} href={'#'+id}>{s}</a>)}</footer></div>
}
