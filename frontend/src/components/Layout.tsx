import { BriefcaseBusiness, LayoutDashboard, ListChecks, Mail, UserRound, Settings, Moon, Sun, Menu, X, CheckCircle2 } from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { useStore } from '../store';
import { cn } from '../lib/utils';

const nav = [
  { to: '/', text: 'Dashboard', icon: LayoutDashboard },
  { to: '/jobs', text: 'Jobs', icon: BriefcaseBusiness },
  { to: '/applications', text: 'Applications', icon: ListChecks },
  { to: '/responses', text: 'Responses', icon: Mail },
] as const;

export function Layout() {
  const { theme, setTheme, notice } = useStore();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const menuButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);

  const iconLink = (to: string, label: string, Icon: typeof UserRound) => (
    <NavLink end to={to} aria-label={label} title={label} onClick={()=>setOpen(false)}
      className={({ isActive }) => cn('icon-button', isActive && 'active-icon')}>
      <Icon size={20} />
    </NavLink>
  );

  const navigation = (mobile = false) => nav.map(({ to, text, icon: Icon }) => (
    <NavLink key={to} to={to} end
      className={({ isActive }) => cn('nav-item', isActive && 'active')}
      onClick={mobile ? () => setOpen(false) : undefined}>
      <Icon size={mobile ? 18 : 17} />{text}
    </NavLink>
  ));

  return (
    <>
      <header className="topbar" onKeyDown={event=>{if(open&&event.key==="Escape"){setOpen(false);menuButton.current?.focus();}}}>
        <div className="topbar-inner">
          <Link to="/" className="brand" aria-label="WrapYourJob dashboard" onClick={()=>setOpen(false)}>
            <span className="brand-mark"><BriefcaseBusiness size={23} strokeWidth={2.4} /></span>
            <span>Wrap<span className="brand-accent">YourJob</span></span>
          </Link>
          <nav className="desktop-nav" aria-label="Main navigation">{navigation()}</nav>
          <div className="top-actions">
            <button type="button" className="icon-button" aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
              onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} title="Toggle theme">
              {theme === 'light' ? <Moon size={20} /> : <Sun size={20} />}
            </button>
            {iconLink('/profile', 'Profile', UserRound)}
            {iconLink('/settings', 'Settings', Settings)}
            <button ref={menuButton} type="button" className="icon-button mobile-menu-button"
              aria-label={open ? 'Close navigation' : 'Open navigation'} aria-expanded={open}
              onClick={() => setOpen(!open)}>
              {open ? <X size={22} /> : <Menu size={22} />}
            </button>
          </div>
        </div>
        {open && <nav className="mobile-nav" aria-label="Mobile navigation">{navigation(true)}</nav>}
      </header>
      <main className="main">
        <Outlet />
        <footer><span>WrapYourJob · Personal workspace</span><span>Demo mode - no live engines connected</span></footer>
      </main>
      {notice && <div role="status" className="toast"><CheckCircle2 size={20} />{notice}</div>}
    </>
  );
}
