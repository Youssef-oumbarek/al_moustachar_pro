import {useEffect,useState} from 'react';
import {api} from '../services/api';
import {User,Language} from '../types';

export function Dashboard({user,language,open,audits}:{user:User;language:Language;open:(tab:string)=>void;audits:number}){
  const t=(fr:string,ar:string)=>language==='ar'?ar:fr;
  const [rows,setRows]=useState<{reference:string;status:string;kind:string;title:string}[]|null>(null);
  const [error,setError]=useState(false);
  const [filter,setFilter]=useState('');
  useEffect(()=>{
    let active=true;
    Promise.all([api.listEFiling(),api.listMediation()]).then(([cases,agreements])=>{
      if(active)setRows([...cases.map(c=>({...c,kind:'efiling',title:c.claim_subject})),...agreements.map(m=>({...m,kind:'mediation',title:m.dispute_subject}))]);
    }).catch(()=>{if(active)setError(true)});
    return ()=>{active=false};
  },[user.user_id]);
  const matches = rows?.filter(r => [r.reference,r.title,r.status].some(value=>value.toLowerCase().includes(filter.trim().toLowerCase())));
  return <section className="desk"><small>{t('ESPACE PERSONNEL','الفضاء الشخصي')}</small><h1>{user.full_name || user.email}</h1><div className="desk-stats">{[[t('Dossiers E-Filing','الملفات'),rows?.filter(r=>r.kind==='efiling').length],[t('Médiations en cours','الوساطات الجارية'),rows?.filter(r=>r.kind==='mediation'&&!/clos|closed|homologué$|rejeté$/i.test(r.status)).length],[t('Audits réalisés cette session','التدقيقات خلال الجلسة'),audits]].map(([label,n])=><div key={label}><strong>{n??'—'}</strong>{label}</div>)}</div>
  <div className="desk-actions">{[['efiling',t('Déposer une requête','إيداع طلب')],['mediation',t('Ouvrir une médiation','بدء وساطة')],['document',t('Auditer un contrat','تدقيق عقد')],['case_tracking',t('Consulter la chronologie','عرض التسلسل الزمني')]].map(([id,label])=><button key={id} onClick={()=>open(id)}>{label}</button>)}</div>
  <h2>{t('Registre des démarches','سجل الإجراءات')}</h2><input aria-label={t('Filtrer','تصفية')} placeholder={t('Référence, objet ou statut…','المرجع أو الموضوع أو الحالة…')} value={filter} onChange={e=>setFilter(e.target.value)}/>
  {error?<p role="alert">{t('Chargement impossible.','تعذر التحميل.')}</p>:!rows?<p>{t('Chargement…','جار التحميل…')}</p>:<ul>{matches?.map(r=><li key={r.reference}><strong>{r.title}</strong><bdi>{r.reference}</bdi><span>{r.status}</span></li>)}{rows.length>0 && !matches?.length && <li>{t('Aucune démarche ne correspond à votre recherche.','لا توجد إجراءات تطابق بحثك.')}</li>}{!rows.length&&<li>{t('Aucune démarche enregistrée.','لا توجد إجراءات مسجلة.')}</li>}</ul>}</section>
}
