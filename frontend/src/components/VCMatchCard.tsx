import { Building2, TrendingUp } from "lucide-react";
import { VCMatch } from "@/data/mockVCs";
import { Badge } from "@/components/ui/badge";

interface VCMatchCardProps {
  match: VCMatch;
  onClick: () => void;
  isBlurred?: boolean;
  rank: number;
}

export const VCMatchCard = ({ match, onClick, isBlurred, rank }: VCMatchCardProps) => {
  return (
    <div
      onClick={!isBlurred ? onClick : undefined}
      className={`group relative bg-gradient-glass backdrop-blur-glass border border-border rounded-2xl p-6 shadow-soft hover:shadow-glass transition-all duration-300 ${
        !isBlurred ? "cursor-pointer hover:scale-[1.02]" : "pointer-events-none"
      } ${isBlurred ? "blur-sm" : ""}`}
    >
      {/* Rank Badge */}
      <div className="absolute -top-3 -left-3 w-8 h-8 bg-gradient-primary rounded-full flex items-center justify-center text-white text-sm font-bold shadow-glass">
        {rank}
      </div>

      <div className="flex items-start justify-between mb-4">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-gradient-accent flex items-center justify-center shadow-soft">
            <Building2 className="h-6 w-6 text-white" />
          </div>
          <div>
            <h3 className="font-semibold text-lg text-foreground group-hover:text-primary transition-colors">
              {match.firmName}
            </h3>
            <p className="text-sm text-muted-foreground">{match.partnerName}</p>
          </div>
        </div>
      </div>

      {/* Match Score */}
      <div className="mb-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <TrendingUp className="h-3 w-3" />
            Match Score
          </span>
          <span className="text-sm font-bold bg-gradient-primary bg-clip-text text-transparent">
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

      {/* Evidence Chips */}
      <div className="flex flex-wrap gap-2">
        {match.evidenceChips.map((chip, idx) => (
          <Badge
            key={idx}
            variant="secondary"
            className="text-xs bg-secondary/80 hover:bg-secondary border-0"
          >
            {chip}
          </Badge>
        ))}
      </div>
    </div>
  );
};
