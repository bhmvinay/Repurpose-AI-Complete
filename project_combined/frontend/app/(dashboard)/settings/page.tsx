"use client";
import { useState } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

function Row({ label, desc, children }: { label: string; desc: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 py-4">
      <div><p className="text-sm font-medium">{label}</p><p className="text-xs text-muted-foreground">{desc}</p></div>
      {children}
    </div>
  );
}

export default function SettingsPage() {
  const [notif, setNotif] = useState({ product: true, weekly: true, marketing: false });
  return (
    <div>
      <PageHeader eyebrow="Account" title="Settings" description="Control notifications, security, and workspace preferences." />

      <Tabs defaultValue="general">
        <TabsList>
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="notifications">Notifications</TabsTrigger>
          <TabsTrigger value="security">Security</TabsTrigger>
          <TabsTrigger value="api">API</TabsTrigger>
        </TabsList>

        <TabsContent value="general">
          <Card>
            <CardHeader><CardTitle>Workspace preferences</CardTitle></CardHeader>
            <CardContent className="divide-y divide-border">
              <Row label="Default output language" desc="Used for AI-generated captions and summaries">
                <Select defaultValue="en"><SelectTrigger className="w-40"><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem value="en">English</SelectItem><SelectItem value="es">Spanish</SelectItem><SelectItem value="fr">French</SelectItem><SelectItem value="hi">Hindi</SelectItem></SelectContent>
                </Select>
              </Row>
              <Row label="Default aspect ratio" desc="Applied to new AI video generations">
                <Select defaultValue="9:16"><SelectTrigger className="w-40"><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem value="9:16">9:16</SelectItem><SelectItem value="1:1">1:1</SelectItem><SelectItem value="16:9">16:9</SelectItem></SelectContent>
                </Select>
              </Row>
              <Row label="Auto-publish generated posts" desc="Skip manual review before posting">
                <Switch />
              </Row>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="notifications">
          <Card>
            <CardHeader><CardTitle>Notifications</CardTitle><CardDescription>Choose what you want to hear about</CardDescription></CardHeader>
            <CardContent className="divide-y divide-border">
              <Row label="Product updates" desc="New features and improvements"><Switch checked={notif.product} onCheckedChange={(v) => setNotif((s) => ({ ...s, product: v }))} /></Row>
              <Row label="Weekly performance digest" desc="A Monday summary of your content stats"><Switch checked={notif.weekly} onCheckedChange={(v) => setNotif((s) => ({ ...s, weekly: v }))} /></Row>
              <Row label="Marketing emails" desc="Tips, offers, and promotions"><Switch checked={notif.marketing} onCheckedChange={(v) => setNotif((s) => ({ ...s, marketing: v }))} /></Row>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="security">
          <Card>
            <CardHeader><CardTitle>Security</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5"><Label>Current password</Label><Input type="password" /></div>
              <div className="space-y-1.5"><Label>New password</Label><Input type="password" /></div>
              <Button>Update password</Button>
              <Row label="Two-factor authentication" desc="Add an extra layer of security to your account"><Switch /></Row>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="api">
          <Card>
            <CardHeader><CardTitle>API access</CardTitle><CardDescription>Use these credentials to call the Repurpose API</CardDescription></CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5">
                <Label>API key</Label>
                <div className="flex gap-2"><Input readOnly value="sk_live_51H9x...redacted" className="font-mono text-xs" /><Button variant="outline">Copy</Button></div>
              </div>
              <Button variant="outline">Regenerate key</Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
