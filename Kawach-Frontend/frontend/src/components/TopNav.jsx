import React, { useState } from 'react';
import { Logo } from './Logo';
import { Badge } from './ui/badge';
import { Bell, User, Settings } from 'lucide-react';
import { Button } from './ui/button';
import { NotificationPanel } from './NotificationPanel';

export const TopNav = ({ systemStatus = 'live', threatLevel = 'low', alertCount = 3 }) => {
  const [showNotifications, setShowNotifications] = useState(false);
  const statusConfig = {
    live: { label: 'SYSTEM LIVE', variant: 'success' },
    degraded: { label: 'DEGRADED', variant: 'warning' },
    offline: { label: 'OFFLINE', variant: 'destructive' }
  };

  const threatConfig = {
    low: { label: 'LOW', variant: 'success' },
    medium: { label: 'MEDIUM', variant: 'warning' },
    high: { label: 'HIGH', variant: 'destructive' },
    critical: { label: 'CRITICAL', variant: 'destructive' }
  };

  return (
    <nav className="sticky top-0 z-50 border-b border-border bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/80">
      <div className="flex h-16 items-center justify-between px-6">
        {/* Logo */}
        <Logo />

        {/* Status Indicators */}
        <div className="flex items-center gap-6">
          {/* System Status */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground uppercase tracking-wider">Status:</span>
            <Badge 
              variant={statusConfig[systemStatus].variant}
              className="font-mono text-xs"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-current mr-1.5 pulse-glow" />
              {statusConfig[systemStatus].label}
            </Badge>
          </div>

          {/* Threat Level */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground uppercase tracking-wider">Threat:</span>
            <Badge 
              variant={threatConfig[threatLevel].variant}
              className="font-mono text-xs"
            >
              {threatConfig[threatLevel].label}
            </Badge>
          </div>

          {/* Divider */}
          <div className="h-8 w-px bg-border" />

          {/* Notifications */}
          <Button 
            variant="ghost" 
            size="icon" 
            className="relative"
            onClick={() => setShowNotifications(true)}
          >
            <Bell className="h-5 w-5" />
            {alertCount > 0 && (
              <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-destructive text-destructive-foreground text-[10px] font-bold flex items-center justify-center">
                {alertCount}
              </span>
            )}
          </Button>

          {/* Settings */}
          <Button variant="ghost" size="icon">
            <Settings className="h-5 w-5" />
          </Button>

          {/* User */}
          <Button variant="ghost" size="icon">
            <User className="h-5 w-5" />
          </Button>
        </div>
      </div>

      {/* Notification Panel */}
      <NotificationPanel 
        isOpen={showNotifications} 
        onClose={() => setShowNotifications(false)} 
      />
    </nav>
  );
};