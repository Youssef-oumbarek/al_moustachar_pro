import React from 'react';
import {
  Scale,
  MessageSquare,
  Calculator,
  FileText,
  ShieldCheck,
  LogIn,
  LogOut,
  FilePlus,
  FolderSearch,
  Briefcase,
  Handshake,
  Library,
  RefreshCw,
  Users,
} from 'lucide-react';
import { Language, User } from '../types';
import { getRoleLabel, isAdminRole, isLawyerRole } from '../utils/roles';
import { demoEnabled } from '../demo';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  language: Language;
  setLanguage: (lang: Language) => void;
  user: User | null;
  onOpenAuth: () => void;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentTab,
  setCurrentTab,
  language,
  setLanguage,
  user,
  onOpenAuth,
  onLogout,
}) => {
  const isAr = language === 'ar';

  const navItems = [
    ...(user ? [{id:'dashboard',label:isAr?'لوحة القيادة':'Tableau de bord',icon:Scale}] : []),
    {
      id: 'chat',
      label: isAr ? 'المستشار القانوني' : 'Assistant Juridique',
      icon: MessageSquare,
    },
    {
      id: 'case_tracking',
      label: isAr ? 'تتبع الملفات' : 'Suivi de Dossier',
      icon: FolderSearch,
      badge: isAr ? 'المحاكم' : 'Justice',
    },
    {
      id: 'case_workspaces',
      label: isAr ? 'فضاء الملفات' : 'Espaces Dossiers',
      icon: Briefcase,
    },
    {
      id: 'efiling',
      label: isAr ? 'إيداع الطلبات' : 'E-Filing',
      icon: FilePlus,
      badge: isAr ? 'جديد' : 'Nouveau',
    },
    {
      id: 'mediation',
      label: isAr ? 'الوساطة والصلح' : 'Médiation',
      icon: Handshake,
      badge: isAr ? 'صلح' : 'Amiable',
    },
    {
      id: 'library',
      label: isAr ? 'الخزانة القانونية' : 'Bibliothèque',
      icon: Library,
    },
    {
      id: 'inheritance',
      label: isAr ? 'حساب الميراث' : 'Héritage',
      icon: Calculator,
    },
    {
      id: 'document',
      label: isAr ? 'تدقيق العقود' : 'Audit Contrats',
      icon: FileText,
    },
    {
      id: 'jurist',
      label: isAr ? 'بوابة الفقهاء' : 'Portail Juriste',
      icon: ShieldCheck,
      badge: isAr ? 'إشراف' : 'HITL',
    },
    {
      id: 'admin_supervision',
      label: isAr ? 'الإشراف الإداري' : 'Supervision Admin',
      icon: Users,
      badge: isAr ? 'مسؤول' : 'Admin',
    },
  ];

  const userName = user?.full_name || user?.email.split('@')[0] || '';
  const canUseJuristPortal = isLawyerRole(user?.role) || isAdminRole(user?.role);
  const visibleNavItems = navItems.filter((item) => {
    if (item.id === 'case_workspaces') return demoEnabled;
    if (item.id === 'jurist') return canUseJuristPortal;
    if (item.id === 'admin_supervision') return isAdminRole(user?.role);
    return true;
  });
  const [expanded, setExpanded] = React.useState<string | null>(null);
  const nav = React.useRef<HTMLElement>(null);
  React.useEffect(() => {
    if (!expanded) return;
    const closeOutside = (event: PointerEvent) => {
      if (!nav.current?.contains(event.target as Node)) setExpanded(null);
    };
    document.addEventListener('pointerdown', closeOutside);
    return () => document.removeEventListener('pointerdown', closeOutside);
  }, [expanded]);
  const groups = [
    {label: isAr ? 'الاستشارة والتحليل' : 'Consultation & Analyse', ids: ['chat','document','inheritance','library']},
    {label: isAr ? 'الإجراءات والملفات' : 'Démarches & Dossiers', ids: ['dashboard','efiling','mediation','case_tracking','case_workspaces']},
    {label: isAr ? 'المراجعة والإشراف' : 'Revue & Supervision', ids: ['jurist','admin_supervision']},
  ];
  const roleLabel = user ? getRoleLabel(user.role, language) : '';
  const roleBadgeClass = isAdminRole(user?.role)
    ? 'navbar-user__badge--admin'
    : isLawyerRole(user?.role)
      ? 'navbar-user__badge--jurist'
      : 'navbar-user__badge--citizen';

  return (
    <header className="app-header">
      <div className="app-header__inner">

          {/* Brand — always at inline-start (right in RTL, left in LTR) */}
          <button
            type="button"
            className="navbar-brand"
            onClick={() => setCurrentTab(user ? (isAdminRole(user.role) ? 'admin_supervision' : isLawyerRole(user.role) ? 'jurist' : 'dashboard') : 'home')}
            aria-label={isAr ? 'المستشار — الصفحة الرئيسية' : 'AL-MOUSTACHAR — Accueil'}
          >
            <span className="navbar-brand__mark" aria-hidden="true">
              <Scale size={22} />
            </span>
            <span className="navbar-brand__text">
              <span className="navbar-brand__title">
                <bdi lang="fr">AL-MOUSTACHAR</bdi>
                <span className="navbar-brand__ar" lang="ar" dir="rtl">
                  المستشار
                </span>
              </span>
              <span className="navbar-brand__subtitle">
                {isAr
                  ? 'المنصة القضائية الموحدة للمملكة المغربية'
                  : 'Plateforme Judiciaire Unifiée du Royaume du Maroc'}
              </span>
            </span>
          </button>

        <nav id="workspace-nav" className="top-groups" ref={nav}
          onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setExpanded(null); }}
          onKeyDown={event => {
            if (event.key === 'Escape' && expanded) {
              nav.current?.querySelector<HTMLButtonElement>('[aria-expanded="true"]')?.focus();
              setExpanded(null);
            }
          }} aria-label={isAr ? 'التنقل الرئيسي' : 'Navigation principale'}>
          {groups.map(group=>{
            const items=group.ids.flatMap(id=>visibleNavItems.filter(item=>item.id===id));
            const id = group.ids[0];
            const shown = expanded === id;
            return items.length > 0 && <div className="top-group" key={id}>
              <button className="group-trigger" data-active={group.ids.includes(currentTab)}
                aria-expanded={shown} aria-controls={'group-'+id}
                onClick={()=>setExpanded(shown ? null : id)}>{group.label} <span aria-hidden="true">⌄</span></button>
              <div className="group-panel" id={'group-'+id} hidden={!shown}>{items.map((item) => {
            const Icon = item.icon;
            const active = currentTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                data-service={item.id}
                className={`navbar-link${active ? ' is-active' : ''}`}
                onClick={() => {setCurrentTab(item.id);setExpanded(null)}}
                aria-current={active ? 'page' : undefined}
              >
                <Icon size={16} color="currentColor" aria-hidden="true" />
                <span>{item.label}</span>
                {item.badge && <span className="navbar-link__badge">{item.badge}</span>}
              </button>
            );
          })}</div></div>})}
        </nav>
          {/* Actions — always at inline-end */}
          <div className="navbar-actions">
            <div
              className="lang-switch"
              role="group"
              aria-label={isAr ? 'تغيير لغة الواجهة' : "Changer la langue de l'interface"}
            >
              <button
                type="button"
                className={`lang-switch__btn${isAr ? ' is-active' : ''}`}
                onClick={() => setLanguage('ar')}
                aria-pressed={isAr}
                lang="ar"
              >
                العربية
              </button>
              <button
                type="button"
                className={`lang-switch__btn${!isAr ? ' is-active' : ''}`}
                onClick={() => setLanguage('fr')}
                aria-pressed={!isAr}
                lang="fr"
              >
                FR
              </button>
            </div>

            {user ? (
              <div className="navbar-user">
                <span
                  className={`navbar-user__badge ${roleBadgeClass}`}
                  title={user.email}
                >
                  {userName} ({roleLabel})
                </span>
                <button
                  type="button"
                  className="navbar-user__switch"
                  onClick={onOpenAuth}
                  title={isAr ? 'تغيير الدور (وضع تجريبي)' : 'Changer de rôle (démo)'}
                  aria-label={isAr ? 'تغيير الدور' : 'Changer de rôle'}
                >
                  <Users size={16} />
                </button>
                <button type="button" className="navbar-user__switch" onClick={()=>window.location.reload()} aria-label={isAr?'تحديث':'Rafraîchir'} title={isAr?'تحديث':'Rafraîchir'}><RefreshCw size={16}/></button>
                <button
                  type="button"
                  className="navbar-user__logout"
                  onClick={onLogout}
                  title={isAr ? 'تسجيل الخروج' : 'Se déconnecter'}
                  aria-label={isAr ? 'تسجيل الخروج' : 'Se déconnecter'}
                >
                  <LogOut size={16} />
                </button>
              </div>
            ) : (
              <button
                type="button"
                className="navbar-auth"
                onClick={onOpenAuth}
                aria-label={isAr ? 'تسجيل الدخول' : 'Connexion'}
              >
                <LogIn size={14} aria-hidden="true" />
                <span className="navbar-auth__label">{isAr ? 'تسجيل الدخول' : 'Connexion'}</span>
              </button>
            )}
          </div>


      </div>
    </header>
  );
};
