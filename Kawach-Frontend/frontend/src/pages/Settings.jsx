import React, { useState } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Switch } from '../components/ui/switch';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Separator } from '../components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  Settings as SettingsIcon, 
  Shield, 
  Bell, 
  Brain, 
  Database,
  User,
  Lock,
  Palette,
  Save
} from 'lucide-react';
import { toast } from 'sonner';

export const Settings = () => {
  const [settings, setSettings] = useState({
    // Detection Settings
    realTimeScanning: true,
    autoBlock: true,
    mlConfidenceThreshold: 85,
    falsePositiveReduction: true,
    
    // Notification Settings
    emailNotifications: true,
    pushNotifications: true,
    criticalAlerts: true,
    weeklyReports: true,
    notificationEmail: 'admin@kawach.navy.in',
    
    // System Settings
    autoRetrain: true,
    retrainInterval: 24,
    logRetention: 90,
    sessionTimeout: 30,
    
    // Display Settings
    darkMode: true,
    compactView: false,
    animationsEnabled: true
  });

  const handleSave = () => {
    toast.success('Settings saved successfully');
  };

  const handleReset = () => {
    toast.info('Settings reset to defaults');
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">System Settings</h1>
        <p className="text-muted-foreground mt-1">
          Configure KAWACH detection, notifications, and system preferences
        </p>
      </div>

      <Tabs defaultValue="detection" className="space-y-6">
        <TabsList className="grid w-full grid-cols-5 lg:w-[600px]">
          <TabsTrigger value="detection">
            <Shield className="h-4 w-4 mr-2" />
            Detection
          </TabsTrigger>
          <TabsTrigger value="notifications">
            <Bell className="h-4 w-4 mr-2" />
            Alerts
          </TabsTrigger>
          <TabsTrigger value="ml">
            <Brain className="h-4 w-4 mr-2" />
            ML Model
          </TabsTrigger>
          <TabsTrigger value="system">
            <Database className="h-4 w-4 mr-2" />
            System
          </TabsTrigger>
          <TabsTrigger value="account">
            <User className="h-4 w-4 mr-2" />
            Account
          </TabsTrigger>
        </TabsList>

        {/* Detection Settings */}
        <TabsContent value="detection" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Shield className="h-5 w-5 text-primary" />
              Threat Detection Configuration
            </h3>
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Real-time Scanning</Label>
                  <p className="text-sm text-muted-foreground">
                    Continuously monitor all incoming network traffic
                  </p>
                </div>
                <Switch 
                  checked={settings.realTimeScanning}
                  onCheckedChange={(checked) => setSettings({...settings, realTimeScanning: checked})}
                />
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Auto-block Threats</Label>
                  <p className="text-sm text-muted-foreground">
                    Automatically block confirmed critical threats
                  </p>
                </div>
                <Switch 
                  checked={settings.autoBlock}
                  onCheckedChange={(checked) => setSettings({...settings, autoBlock: checked})}
                />
              </div>
              <Separator />
              <div className="space-y-2">
                <Label className="text-base">ML Confidence Threshold</Label>
                <p className="text-sm text-muted-foreground mb-2">
                  Minimum confidence score to flag as anomaly: {settings.mlConfidenceThreshold}%
                </p>
                <Input 
                  type="range" 
                  min="50" 
                  max="99" 
                  value={settings.mlConfidenceThreshold}
                  onChange={(e) => setSettings({...settings, mlConfidenceThreshold: e.target.value})}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Low (50%)</span>
                  <span>High (99%)</span>
                </div>
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">False Positive Reduction</Label>
                  <p className="text-sm text-muted-foreground">
                    Use advanced ML techniques to minimize false alarms
                  </p>
                </div>
                <Switch 
                  checked={settings.falsePositiveReduction}
                  onCheckedChange={(checked) => setSettings({...settings, falsePositiveReduction: checked})}
                />
              </div>
            </div>
          </Card>
        </TabsContent>

        {/* Notification Settings */}
        <TabsContent value="notifications" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Alert & Notification Preferences
            </h3>
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Email Notifications</Label>
                  <p className="text-sm text-muted-foreground">
                    Receive alerts via email
                  </p>
                </div>
                <Switch 
                  checked={settings.emailNotifications}
                  onCheckedChange={(checked) => setSettings({...settings, emailNotifications: checked})}
                />
              </div>
              {settings.emailNotifications && (
                <div className="space-y-2 pl-6">
                  <Label>Email Address</Label>
                  <Input 
                    type="email" 
                    value={settings.notificationEmail}
                    onChange={(e) => setSettings({...settings, notificationEmail: e.target.value})}
                  />
                </div>
              )}
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Push Notifications</Label>
                  <p className="text-sm text-muted-foreground">
                    Real-time browser notifications
                  </p>
                </div>
                <Switch 
                  checked={settings.pushNotifications}
                  onCheckedChange={(checked) => setSettings({...settings, pushNotifications: checked})}
                />
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Critical Alerts Only</Label>
                  <p className="text-sm text-muted-foreground">
                    Only notify for critical severity threats
                  </p>
                </div>
                <Switch 
                  checked={settings.criticalAlerts}
                  onCheckedChange={(checked) => setSettings({...settings, criticalAlerts: checked})}
                />
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Weekly Summary Reports</Label>
                  <p className="text-sm text-muted-foreground">
                    Receive weekly threat intelligence summaries
                  </p>
                </div>
                <Switch 
                  checked={settings.weeklyReports}
                  onCheckedChange={(checked) => setSettings({...settings, weeklyReports: checked})}
                />
              </div>
            </div>
          </Card>
        </TabsContent>

        {/* ML Settings */}
        <TabsContent value="ml" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Brain className="h-5 w-5 text-primary" />
              Machine Learning Model Configuration
            </h3>
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Automatic Model Retraining</Label>
                  <p className="text-sm text-muted-foreground">
                    Periodically retrain model with new data
                  </p>
                </div>
                <Switch 
                  checked={settings.autoRetrain}
                  onCheckedChange={(checked) => setSettings({...settings, autoRetrain: checked})}
                />
              </div>
              {settings.autoRetrain && (
                <div className="space-y-2 pl-6">
                  <Label>Retrain Interval (hours)</Label>
                  <Input 
                    type="number" 
                    min="1" 
                    max="168"
                    value={settings.retrainInterval}
                    onChange={(e) => setSettings({...settings, retrainInterval: e.target.value})}
                  />
                </div>
              )}
              <Separator />
              <div className="space-y-3">
                <Label className="text-base">Current Model Information</Label>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-muted-foreground">Model Version</p>
                    <p className="font-mono font-semibold">v3.2.1</p>
                  </div>
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-muted-foreground">Algorithm</p>
                    <p className="font-mono font-semibold">Isolation Forest</p>
                  </div>
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-muted-foreground">Training Samples</p>
                    <p className="font-mono font-semibold">2.3M</p>
                  </div>
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-muted-foreground">Accuracy</p>
                    <p className="font-mono font-semibold text-success">96.8%</p>
                  </div>
                </div>
              </div>
              <Separator />
              <div className="space-y-2">
                <Button variant="outline" className="w-full">
                  <Brain className="h-4 w-4 mr-2" />
                  Manually Trigger Retraining
                </Button>
              </div>
            </div>
          </Card>
        </TabsContent>

        {/* System Settings */}
        <TabsContent value="system" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Database className="h-5 w-5 text-primary" />
              System Configuration
            </h3>
            <div className="space-y-6">
              <div className="space-y-2">
                <Label className="text-base">Log Retention Period (days)</Label>
                <Input 
                  type="number" 
                  min="7" 
                  max="365"
                  value={settings.logRetention}
                  onChange={(e) => setSettings({...settings, logRetention: e.target.value})}
                />
                <p className="text-sm text-muted-foreground">
                  How long to keep historical log data
                </p>
              </div>
              <Separator />
              <div className="space-y-2">
                <Label className="text-base">Session Timeout (minutes)</Label>
                <Input 
                  type="number" 
                  min="5" 
                  max="120"
                  value={settings.sessionTimeout}
                  onChange={(e) => setSettings({...settings, sessionTimeout: e.target.value})}
                />
                <p className="text-sm text-muted-foreground">
                  Automatic logout after inactivity
                </p>
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Dark Mode</Label>
                  <p className="text-sm text-muted-foreground">
                    Use dark theme interface
                  </p>
                </div>
                <Switch 
                  checked={settings.darkMode}
                  onCheckedChange={(checked) => setSettings({...settings, darkMode: checked})}
                />
              </div>
              <Separator />
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="text-base">Enable Animations</Label>
                  <p className="text-sm text-muted-foreground">
                    Show transition animations and effects
                  </p>
                </div>
                <Switch 
                  checked={settings.animationsEnabled}
                  onCheckedChange={(checked) => setSettings({...settings, animationsEnabled: checked})}
                />
              </div>
            </div>
          </Card>
        </TabsContent>

        {/* Account Settings */}
        <TabsContent value="account" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <User className="h-5 w-5 text-primary" />
              Account & Security
            </h3>
            <div className="space-y-6">
              <div className="space-y-2">
                <Label>Username</Label>
                <Input value="admin" disabled />
              </div>
              <Separator />
              <div className="space-y-2">
                <Label>Role</Label>
                <Input value="System Administrator" disabled />
              </div>
              <Separator />
              <div className="space-y-2">
                <Label>Change Password</Label>
                <Button variant="outline" className="w-full">
                  <Lock className="h-4 w-4 mr-2" />
                  Update Password
                </Button>
              </div>
              <Separator />
              <div className="space-y-2">
                <Label className="text-base">Two-Factor Authentication</Label>
                <p className="text-sm text-muted-foreground mb-2">
                  Add an extra layer of security to your account
                </p>
                <Badge variant="success">Enabled</Badge>
              </div>
            </div>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Action Buttons */}
      <div className="flex gap-3 justify-end">
        <Button variant="outline" onClick={handleReset}>
          Reset to Defaults
        </Button>
        <Button onClick={handleSave}>
          <Save className="h-4 w-4 mr-2" />
          Save Changes
        </Button>
      </div>
    </div>
  );
};