import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Activity, 
  AlertTriangle, 
  Clock, 
  FileCheck, 
  Brain, 
  FileText, 
  HeartPulse,
  Settings,
  Globe,
  Globe2,
  TrendingUp,
  Sparkles
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Separator } from './ui/separator';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/live-traffic', label: 'Live Traffic', icon: Activity },
  { path: '/network-map', label: 'Global Threat Map', icon: Globe2 },
  { path: '/timeline', label: 'Anomaly Timeline', icon: Clock },
  { path: '/recommendations', label: 'Rule Recommendations', icon: FileCheck },
];

const intelligenceItems = [
  { path: '/global-intelligence', label: 'Global Intelligence', icon: Globe },
  { path: '/threat-prediction', label: 'Threat Prediction', icon: TrendingUp },
  { path: '/ai-capabilities', label: 'AI Capabilities', icon: Sparkles },
];

const systemItems = [
  { path: '/models', label: 'Models & Baselines', icon: Brain },
  { path: '/reports', label: 'Reports & Metrics', icon: FileText },
  { path: '/system-health', label: 'System Health', icon: HeartPulse },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export const Sidebar = () => {
  return (
    <aside className="w-64 border-r border-border bg-card flex flex-col">
      <div className="flex-1 overflow-y-auto py-6">
        <nav className="space-y-1 px-3">
          {/* Main Navigation */}
          <div className="mb-4">
            <p className="px-3 mb-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Operations
            </p>
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary/10 text-primary border border-primary/20'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <item.icon className={cn('h-5 w-5 flex-shrink-0', isActive && 'text-primary')} />
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </div>

          <Separator className="my-4" />

          {/* Intelligence Section */}
          <div className="mb-4">
            <p className="px-3 mb-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Intelligence
            </p>
            {intelligenceItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary/10 text-primary border border-primary/20'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <item.icon className={cn('h-5 w-5 flex-shrink-0', isActive && 'text-primary')} />
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </div>

          <Separator className="my-4" />

          {/* System Section */}
          <div>
            <p className="px-3 mb-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              System
            </p>
            {systemItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary/10 text-primary border border-primary/20'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <item.icon className={cn('h-5 w-5 flex-shrink-0', isActive && 'text-primary')} />
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </div>
        </nav>
      </div>

      {/* Footer info */}
      <div className="border-t border-border p-4 space-y-2">
        <div className="text-xs text-muted-foreground space-y-1">
          <div className="flex justify-between">
            <span>Version:</span>
            <span className="font-mono text-foreground">v2.1.0</span>
          </div>
          <div className="flex justify-between">
            <span>Uptime:</span>
            <span className="font-mono text-foreground">99.8%</span>
          </div>
        </div>
      </div>
    </aside>
  );
};