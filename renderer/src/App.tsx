// Uygulama kabuğu — sol kenar navigasyonu + sayfa yönlendirme.
import { NavLink, Route, Routes } from 'react-router-dom';

import Dashboard from './pages/Dashboard';
import ProfileEditor from './pages/ProfileEditor';
import RGBStudio from './pages/RGBStudio';
import MacroEditor from './pages/MacroEditor';
import Settings from './pages/Settings';

// Kenar çubuğu bağlantıları
const navItems = [
  { to: '/', label: 'Panel', end: true },
  { to: '/profiles', label: 'Profiller' },
  { to: '/rgb', label: 'RGB Studio' },
  { to: '/macros', label: 'Makrolar' },
  { to: '/settings', label: 'Ayarlar' },
];

export default function App() {
  return (
    <div className="flex h-full">
      {/* Sol navigasyon */}
      <aside className="w-52 shrink-0 bg-surface border-r border-white/5 p-4">
        <h1 className="text-lg font-semibold text-accent mb-6">PeriphManager</h1>
        <nav className="flex flex-col gap-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive ? 'bg-accent/15 text-accent' : 'text-gray-300 hover:bg-white/5'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* İçerik alanı */}
      <main className="flex-1 overflow-auto p-6">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/profiles" element={<ProfileEditor />} />
          <Route path="/profiles/:id" element={<ProfileEditor />} />
          <Route path="/rgb" element={<RGBStudio />} />
          <Route path="/macros" element={<MacroEditor />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  );
}
