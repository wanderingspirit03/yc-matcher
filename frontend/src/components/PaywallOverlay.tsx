import { Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import confetti from "canvas-confetti";

interface PaywallOverlayProps {
  onUnlock: () => void;
}

export const PaywallOverlay = ({ onUnlock }: PaywallOverlayProps) => {
  const handleUnlock = () => {
    // Trigger confetti
    const duration = 3000;
    const animationEnd = Date.now() + duration;
    const defaults = { startVelocity: 30, spread: 360, ticks: 60, zIndex: 100 };

    const randomInRange = (min: number, max: number) => {
      return Math.random() * (max - min) + min;
    };

    const interval = setInterval(() => {
      const timeLeft = animationEnd - Date.now();

      if (timeLeft <= 0) {
        return clearInterval(interval);
      }

      const particleCount = 50 * (timeLeft / duration);

      confetti({
        ...defaults,
        particleCount,
        origin: { x: randomInRange(0.1, 0.3), y: Math.random() - 0.2 },
      });
      confetti({
        ...defaults,
        particleCount,
        origin: { x: randomInRange(0.7, 0.9), y: Math.random() - 0.2 },
      });
    }, 250);

    onUnlock();
  };

  return (
    <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-t from-background via-background/80 to-transparent backdrop-blur-[2px] z-10">
      <div className="text-center p-8 bg-gradient-glass backdrop-blur-glass border border-border rounded-2xl shadow-glass max-w-md mx-4">
        <div className="w-16 h-16 bg-gradient-primary rounded-full flex items-center justify-center mx-auto mb-4 shadow-glass">
          <Lock className="h-8 w-8 text-white" />
        </div>
        <h3 className="text-2xl font-bold text-foreground mb-2">
          Unlock Full List
        </h3>
        <p className="text-muted-foreground mb-6">
          Get access to all 10 investors and personalized intro emails
        </p>
        <Button
          onClick={handleUnlock}
          className="bg-gradient-primary hover:opacity-90 transition-opacity text-lg px-8 py-6 shadow-glass"
        >
          Unlock for $49
        </Button>
        <p className="text-xs text-muted-foreground mt-4">
          One-time payment • Instant access
        </p>
      </div>
    </div>
  );
};
