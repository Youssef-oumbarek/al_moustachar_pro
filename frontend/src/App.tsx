import React, { useState, useEffect } from 'react';
import { demoEnabled } from './demo';
import { Dashboard } from './components/Dashboard';
import { Landing } from './components/Landing';
import { Navbar } from './components/Navbar';
import { LegalChat } from './components/LegalChat';
import { InheritanceCalculator } from './components/InheritanceCalculator';
import { DocumentAnalysis } from './components/DocumentAnalysis';
import { EFiling } from './components/EFiling';
import { CaseTracking } from './components/CaseTracking';
import { CaseWorkspaces } from './components/CaseWorkspaces';
import { Mediation } from './components/Mediation';
import { LegalLibrary } from './components/LegalLibrary';
import { JuristPortal } from './components/JuristPortal';
import { AdminSupervision } from './components/AdminSupervision';
import { UsageGuide } from './components/UsageGuide';
import { AuthModal } from './components/AuthModal';
import { Language, User } from './types';
import { api } from './services/api';
import { isAdminRole, isLawyerRole } from './utils/roles';
import { clearAccountScopedStorage, pruneAccountScopedStorage } from './utils/session';

export const App: React.FC = () => {
  const [language, setLanguage] = useState<Language>('fr');
  const [currentTab, setCurrentTab] = useState<string>('home');
  const [user, setUser] = useState<User | null>(null);
  const [isAuthOpen, setIsAuthOpen] = useState(false);

  const [registerMode,setRegisterMode] = useState(false);
  const [auditCounts,setAuditCounts] = useState<Record<string,number>>({});
  const [destination,setDestination] = useState('');
  const homeFor = (u: User) => isAdminRole(u.role) ? 'admin_supervision' : isLawyerRole(u.role) ? 'jurist' : 'dashboard';
  // Update HTML dir attribute dynamically
  useEffect(() => {
    document.documentElement.dir = language === 'ar' ? 'rtl' : 'ltr';
    document.documentElement.lang = language;
  }, [language]);

  // Restore the authenticated role after a page reload (the JWT stays in localStorage).
  useEffect(() => {
    const token = localStorage.getItem('almoustachar_token');
    if (!token) return;
    let cancelled = false;
    api
      .getMe()
      .then((me) => {
        if (!cancelled) {
          // Remove references that belong to a different account.
          pruneAccountScopedStorage(me.user_id);
          setUser(me);
          setCurrentTab(homeFor(me));
        }
      })
      .catch(() => {
        localStorage.removeItem('almoustachar_token');
        clearAccountScopedStorage();
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('almoustachar_token');
    clearAccountScopedStorage();
    setAuditCounts({});
    setUser(null);
    setCurrentTab('home');
  };

  const handleAuthSuccess = (authenticated: User, registered?: boolean) => {
    setCurrentTab(destination || (registered ? 'dashboard' : homeFor(authenticated)));
    setDestination('');
    // A new login (or demo role switch) must never inherit the previous
    // account's dossier references or detail views.
    clearAccountScopedStorage();
    setUser(authenticated);
  };

  // Never leave a restricted tab visible after a logout or role downgrade.
  useEffect(() => {
    if (currentTab === 'admin_supervision' && !isAdminRole(user?.role)) {
      setCurrentTab('chat');
    }
    if (currentTab === 'jurist' && !isLawyerRole(user?.role) && !isAdminRole(user?.role)) {
      setCurrentTab('chat');
    }
  }, [currentTab, user?.role]);

  return (
    <div className={currentTab==='home' ? '' : 'workspace'} style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      {currentTab==='home' ? <Landing language={language} toggle={()=>setLanguage(language==='fr'?'ar':'fr')} auth={r=>{setRegisterMode(r);setIsAuthOpen(true)}} open={tab=>{if(!user && ['efiling','mediation','case_tracking'].includes(tab)){setDestination(tab);setRegisterMode(false);setIsAuthOpen(true)}else setCurrentTab(tab)}}/> : <Navbar
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        language={language}
        setLanguage={setLanguage}
        user={user}
        onOpenAuth={() => setIsAuthOpen(true)}
        onLogout={handleLogout}
      />}

      {/* Main Content Area */}
      {currentTab!=='home' && <><main
        key={`${user?.user_id ?? 'anonymous'}:${user?.role ?? 'anonymous'}`}
        style={{ flex: 1, paddingBottom: 40 }}
      >
        {currentTab === 'dashboard' && user && <Dashboard user={user} language={language} open={setCurrentTab} audits={auditCounts[user.user_id] || 0}/>}
        {currentTab === 'chat' && <LegalChat language={language} />}
        {currentTab === 'case_tracking' && (
          <CaseTracking
            language={language}
            user={user}
            onNavigateToWorkspace={demoEnabled ? () => setCurrentTab('case_workspaces') : undefined}
            onOpenAuth={() => setIsAuthOpen(true)}
          />
        )}
        {demoEnabled && currentTab === 'case_workspaces' && (
          <CaseWorkspaces
            language={language}
            user={user}
            onOpenAuth={() => setIsAuthOpen(true)}
            onNavigateToTab={(tab) => setCurrentTab(tab)}
          />
        )}
        {currentTab === 'efiling' && (
          <EFiling
            language={language}
            user={user}
            onOpenAuth={() => setIsAuthOpen(true)}
            onNavigateToTracking={() => setCurrentTab('case_tracking')}
          />
        )}
        {currentTab === 'mediation' && (
          <Mediation
            language={language}
            user={user}
            onOpenAuth={() => setIsAuthOpen(true)}
            onNavigateToCase={() => setCurrentTab('case_tracking')}
          />
        )}
        {currentTab === 'library' && <LegalLibrary language={language} />}
        {currentTab === 'inheritance' && <InheritanceCalculator language={language} />}
        {currentTab === 'document' && <DocumentAnalysis language={language} onCompleted={()=>user && setAuditCounts(counts=>({...counts,[user.user_id]:(counts[user.user_id]||0)+1}))} />}
        {currentTab === 'jurist' && (
          <JuristPortal
            language={language}
            user={user}
            onOpenAuth={() => setIsAuthOpen(true)}
          />
        )}
        {currentTab === 'admin_supervision' && user && isAdminRole(user.role) && (
          <AdminSupervision
            language={language}
            user={user}
            onOpenAuth={() => setIsAuthOpen(true)}
          />
        )}
      </main>

      {/* Footer */}
      <footer style={{
        backgroundColor: '#ffffff',
        borderTop: '1px solid var(--border-subtle)',
        padding: '20px 0',
        textAlign: 'center',
        fontSize: 12,
        color: 'var(--text-muted)',
      }}>
        <div style={{ maxWidth: 1280, margin: '0 auto', padding: '0 20px' }}>
          <p style={{ fontWeight: 600, color: 'var(--primary-navy)', marginBottom: 4 }}>
            AL-MOUSTACHAR (المستشار) — Projet de Fin de Formation LegalTech Marocaine
          </p>
          <p>
            {language === 'ar'
              ? 'مبني بواسطة LangGraph وLangflow وAstra DB وFastAPI وReact. جميع الحقوق محفوظة © 2026.'
              : 'Propulsé par LangGraph, Langflow, Astra DB, FastAPI et React. Tous droits réservés © 2026.'}
          </p>
        </div>
      </footer></>}

      {/* Authentication Modal */}
      {!isAuthOpen && <UsageGuide language={language}/>}
      {isAuthOpen && <AuthModal initialRegister={registerMode}
        isOpen={isAuthOpen}
        onClose={() => {setIsAuthOpen(false);setRegisterMode(false);setDestination('')}}
        onSuccess={handleAuthSuccess}
        language={language}
      />}
    </div>
  );
};

export default App;
