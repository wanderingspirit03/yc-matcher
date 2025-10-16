import { X, Copy, Mail, Linkedin, CheckCircle2, Info } from "lucide-react";
import { VCMatch, generateIntroEmail } from "@/data/mockVCs";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useState } from "react";
import { toast } from "sonner";

interface VCDetailPanelProps {
  match: VCMatch | null;
  onClose: () => void;
  companyInfo: string;
}

export const VCDetailPanel = ({ match, onClose, companyInfo }: VCDetailPanelProps) => {
  const [copied, setCopied] = useState(false);

  if (!match) return null;

  const emailContent = match.emailTemplate || generateIntroEmail(match, companyInfo);

  const handleCopy = () => {
    navigator.clipboard.writeText(emailContent);
    setCopied(true);
    toast.success("Email copied to clipboard!");
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <>
      {/* Overlay */}
      <div
        className="fixed inset-0 bg-background/80 backdrop-blur-sm z-40 animate-fade-in"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="fixed right-0 top-0 h-full w-full md:w-[500px] bg-card border-l border-border shadow-2xl z-50 animate-slide-in-right overflow-y-auto">
        <div className="p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold text-foreground mb-1">
                {match.firmName}
              </h2>
              <p className="text-muted-foreground">{match.partnerName}</p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={onClose}
              className="hover:bg-secondary"
            >
              <X className="h-5 w-5" />
            </Button>
          </div>

          {/* Match Score */}
          <div className="bg-gradient-glass backdrop-blur-glass border border-border rounded-2xl p-4 mb-6 shadow-soft">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-muted-foreground">
                Match Score
              </span>
              <span className="text-2xl font-bold bg-gradient-primary bg-clip-text text-transparent">
                {match.matchScore}%
              </span>
            </div>
            <div className="h-2 bg-secondary rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-primary transition-all duration-500"
                style={{ width: `${match.matchScore}%` }}
              />
            </div>
          </div>

          {/* Contact Info */}
          <div className="space-y-3 mb-6">
            {match.email && (
              <a
                href={`mailto:${match.email}`}
                className="flex items-center gap-3 p-3 bg-secondary/50 rounded-xl hover:bg-secondary transition-colors"
              >
                <Mail className="h-4 w-4 text-primary" />
                <span className="text-sm text-foreground">{match.email}</span>
              </a>
            )}
            {match.linkedIn && (
              <a
                href={match.linkedIn}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-3 p-3 bg-secondary/50 rounded-xl hover:bg-secondary transition-colors"
              >
                <Linkedin className="h-4 w-4 text-primary" />
                <span className="text-sm text-foreground">LinkedIn Profile</span>
              </a>
            )}
            {match.contactHint && (
              <div className="flex items-start gap-3 p-3 bg-secondary/40 rounded-xl border border-border/60">
                <Info className="h-4 w-4 text-primary mt-0.5 flex-shrink-0" />
                <span className="text-sm text-muted-foreground">{match.contactHint}</span>
              </div>
            )}
          </div>

          {/* Investment Thesis */}
          {match.thesis && (
            <div className="mb-6">
              <h3 className="text-sm font-semibold text-foreground mb-2">
                Investment Thesis
              </h3>
              <p className="text-sm text-muted-foreground bg-secondary/30 p-4 rounded-xl">
                {match.thesis}
              </p>
            </div>
          )}

          {/* Portfolio */}
          {match.portfolio && match.portfolio.length > 0 && (
            <div className="mb-6">
              <h3 className="text-sm font-semibold text-foreground mb-3">
                Notable Portfolio
              </h3>
              <div className="flex flex-wrap gap-2">
                {match.portfolio.map((company, idx) => (
                  <Badge
                    key={idx}
                    variant="secondary"
                    className="bg-secondary/80"
                  >
                    {company}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Evidence */}
          <div className="mb-6">
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Why This Match
            </h3>
            <div className="space-y-2">
              {match.evidenceChips.map((chip, idx) => (
                <div
                  key={idx}
                  className="flex items-start gap-2 p-3 bg-gradient-glass backdrop-blur-glass border border-border rounded-xl"
                >
                  <CheckCircle2 className="h-4 w-4 text-primary mt-0.5 flex-shrink-0" />
                  <span className="text-sm text-foreground">{chip}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Email Template */}
          <div className="mb-6">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-foreground">
                Ready-to-Send Email
              </h3>
              <Button
                variant="outline"
                size="sm"
                onClick={handleCopy}
                className="gap-2"
              >
                {copied ? (
                  <>
                    <CheckCircle2 className="h-4 w-4 text-primary" />
                    Copied!
                  </>
                ) : (
                  <>
                    <Copy className="h-4 w-4" />
                    Copy
                  </>
                )}
              </Button>
            </div>
            <div className="bg-secondary/30 p-4 rounded-xl border border-border">
              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono">
                {emailContent}
              </pre>
            </div>
          </div>

          {/* CTA */}
          <Button
            className="w-full bg-gradient-primary hover:opacity-90 transition-opacity"
            onClick={() => match.email && window.open(`mailto:${match.email}`, "_blank")}
            disabled={!match.email}
          >
            <Mail className="h-4 w-4 mr-2" />
            {match.email ? "Send Email" : "Email Not Available"}
          </Button>

          {match.sourceUrl && (
            <p className="text-xs text-muted-foreground mt-4">
              Source:{" "}
              <a
                href={match.sourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-primary"
              >
                {match.sourceUrl}
              </a>
            </p>
          )}
        </div>
      </div>
    </>
  );
};
