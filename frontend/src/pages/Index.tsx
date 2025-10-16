import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { FileUpload } from "@/components/FileUpload";
import { VCMatchCard } from "@/components/VCMatchCard";
import { VCDetailPanel } from "@/components/VCDetailPanel";
import { PaywallOverlay } from "@/components/PaywallOverlay";
import { VCMatch } from "@/data/mockVCs";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Sparkles, Loader2 } from "lucide-react";
import { fetchMatches, ApiError, MatchApiResponse } from "@/lib/api";
import { toast } from "sonner";

const Index = () => {
  const [file, setFile] = useState<File | null>(null);
  const [companyInfo, setCompanyInfo] = useState("");
  const [showResults, setShowResults] = useState(false);
  const [selectedVC, setSelectedVC] = useState<VCMatch | null>(null);
  const [isUnlocked, setIsUnlocked] = useState(false);
  const [matches, setMatches] = useState<VCMatch[]>([]);

  const mutation = useMutation<MatchApiResponse, ApiError, void>({
    mutationFn: async () => fetchMatches({ companyInfo, file }),
    onMutate: () => {
      setShowResults(false);
      setSelectedVC(null);
      setMatches([]);
      setIsUnlocked(false);
    },
    onSuccess: (data) => {
      const payloadMatches = data.matches ?? [];
      setMatches(payloadMatches);
      setSelectedVC(payloadMatches[0] ?? null);
      setShowResults(true);
      if (payloadMatches.length === 0) {
        toast.info("No matches found. Try expanding your description.");
      }
    },
    onError: (error) => {
      const message = error instanceof ApiError ? error.message : "Unable to fetch matches.";
      toast.error(message);
    },
  });

  const isLoading = mutation.isPending;

  const handleFindInvestors = () => {
    if (!file && !companyInfo.trim()) {
      return;
    }
    mutation.mutate();
  };

  const handleReset = () => {
    setFile(null);
    setCompanyInfo("");
    setShowResults(false);
    setIsUnlocked(false);
    setSelectedVC(null);
    setMatches([]);
    mutation.reset();
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-30">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-primary rounded-lg flex items-center justify-center">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <h1 className="text-xl font-bold text-foreground">VC Matcher</h1>
          </div>
          {showResults && (
            <Button variant="outline" onClick={handleReset} size="sm">
              New Search
            </Button>
          )}
        </div>
      </header>

      <main className="container mx-auto px-4 py-12 max-w-6xl">
        {!showResults ? (
          /* Input Section */
          <div className="max-w-2xl mx-auto">
            <div className="text-center mb-12 animate-fade-in">
              <h2 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
                Find Your Perfect
                <br />
                <span className="bg-gradient-primary bg-clip-text text-transparent">
                  VC Match
                </span>
              </h2>
              <p className="text-lg text-muted-foreground">
                Upload your deck or describe your company to get matched with the top 10 VCs
              </p>
            </div>

            <div className="space-y-6 animate-fade-in">
              <FileUpload onFileSelect={setFile} />

              <div className="relative">
                <div className="absolute inset-0 flex items-center">
                  <div className="w-full border-t border-border" />
                </div>
                <div className="relative flex justify-center text-xs uppercase">
                  <span className="bg-background px-2 text-muted-foreground">
                    Or
                  </span>
                </div>
              </div>

              <Textarea
                placeholder="Paste your company description or website link..."
                className="min-h-[150px] resize-none bg-card/50 backdrop-blur-sm border-border focus:border-primary transition-colors"
                value={companyInfo}
                onChange={(e) => setCompanyInfo(e.target.value)}
              />

              <Button
                onClick={handleFindInvestors}
                disabled={(!file && !companyInfo.trim()) || isLoading}
                className="w-full bg-gradient-primary hover:opacity-90 transition-opacity text-lg py-6 shadow-glass"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="h-5 w-5 mr-2 animate-spin" />
                    Finding your matches...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-5 w-5 mr-2" />
                    Find My Investors
                  </>
                )}
              </Button>
            </div>
          </div>
        ) : (
          /* Results Section */
          <div className="animate-fade-in">
            <div className="text-center mb-8">
              <h2 className="text-3xl font-bold text-foreground mb-2">
                Your Top 10 VC Matches
              </h2>
              <p className="text-muted-foreground">
                Ranked by compatibility with your company
              </p>
            </div>

            <div className="relative">
              {matches.length > 0 ? (
                <div className="grid gap-4 md:gap-6">
                  {matches.map((match, idx) => (
                    <VCMatchCard
                      key={match.id}
                      match={match}
                      rank={idx + 1}
                      onClick={() => setSelectedVC(match)}
                      isBlurred={!isUnlocked && idx >= 5}
                    />
                  ))}
                </div>
              ) : (
                <div className="bg-card/50 border border-dashed border-border rounded-2xl p-12 text-center text-muted-foreground">
                  No investors matched your query yet. Try adjusting your description or uploading a different deck.
                </div>
              )}

              {!isUnlocked && matches.length > 0 && (
                <div className="relative mt-[-400px] h-[500px] pointer-events-none">
                  <PaywallOverlay onUnlock={() => setIsUnlocked(true)} />
                </div>
              )}
            </div>
          </div>
        )}
      </main>

      {/* Detail Panel */}
      <VCDetailPanel
        match={selectedVC}
        onClose={() => setSelectedVC(null)}
        companyInfo={companyInfo}
      />
    </div>
  );
};

export default Index;
