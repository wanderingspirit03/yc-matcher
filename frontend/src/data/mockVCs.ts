export interface VCMatch {
  id: string;
  firmName: string;
  partnerName: string;
  matchScore: number;
  evidenceChips: string[];
  email?: string;
  linkedIn?: string;
  thesis?: string;
  portfolio?: string[];
  contactHint?: string;
  sourceUrl?: string;
  emailTemplate?: string;
}

export const mockVCMatches: VCMatch[] = [
  {
    id: "1",
    firmName: "Sequoia Capital",
    partnerName: "Roelof Botha",
    matchScore: 95,
    evidenceChips: [
      "Focus: Enterprise SaaS",
      "Portfolio: Stripe, Zoom",
      "Thesis: Infrastructure scaling"
    ],
    email: "roelof@sequoiacap.com",
    linkedIn: "https://linkedin.com/in/roelofbotha",
    thesis: "We invest in companies building foundational infrastructure for the next generation of technology.",
    portfolio: ["Stripe", "Zoom", "MongoDB", "Snowflake"]
  },
  {
    id: "2",
    firmName: "Andreessen Horowitz",
    partnerName: "Martin Casado",
    matchScore: 92,
    evidenceChips: [
      "Focus: AI/ML Infrastructure",
      "Portfolio: Databricks",
      "Thesis: Enterprise automation"
    ],
    email: "martin@a16z.com",
    linkedIn: "https://linkedin.com/in/martincasado",
    thesis: "Building the picks and shovels for AI-first companies.",
    portfolio: ["Databricks", "Samsara", "Tanium"]
  },
  {
    id: "3",
    firmName: "Benchmark",
    partnerName: "Sarah Tavel",
    matchScore: 89,
    evidenceChips: [
      "Focus: Product-led growth",
      "Portfolio: Pinterest, Nextdoor",
      "Thesis: Network effects"
    ],
    email: "sarah@benchmark.com",
    linkedIn: "https://linkedin.com/in/sarahtavel",
    thesis: "We back founders building enduring consumer networks.",
    portfolio: ["Pinterest", "Nextdoor", "Faire"]
  },
  {
    id: "4",
    firmName: "Accel",
    partnerName: "Dan Levine",
    matchScore: 87,
    evidenceChips: [
      "Focus: Developer tools",
      "Portfolio: Slack, Atlassian",
      "Thesis: Workflow automation"
    ],
    email: "dan@accel.com",
    linkedIn: "https://linkedin.com/in/danlevine",
    thesis: "Investing in tools that empower developers to build faster.",
    portfolio: ["Slack", "Atlassian", "Figma", "UiPath"]
  },
  {
    id: "5",
    firmName: "Greylock Partners",
    partnerName: "Reid Hoffman",
    matchScore: 85,
    evidenceChips: [
      "Focus: B2B platforms",
      "Portfolio: LinkedIn, Airbnb",
      "Thesis: Platform ecosystems"
    ],
    email: "reid@greylock.com",
    linkedIn: "https://linkedin.com/in/reidhoffman",
    thesis: "Building platforms that transform industries through network effects.",
    portfolio: ["LinkedIn", "Airbnb", "Dropbox", "Figma"]
  },
  {
    id: "6",
    firmName: "Lightspeed Venture",
    partnerName: "Nicole Quinn",
    matchScore: 82,
    evidenceChips: [
      "Focus: Consumer social",
      "Portfolio: Snap, Nest",
      "Thesis: Mobile-first products"
    ],
    email: "nicole@lsvp.com",
    linkedIn: "https://linkedin.com/in/nicolequinn",
    thesis: "We back bold founders reshaping consumer behavior.",
    portfolio: ["Snap", "Nest", "AppDirect"]
  },
  {
    id: "7",
    firmName: "Index Ventures",
    partnerName: "Mike Volpi",
    matchScore: 80,
    evidenceChips: [
      "Focus: Infrastructure SaaS",
      "Portfolio: Confluent, Wiz",
      "Thesis: Cloud-native tools"
    ],
    email: "mike@indexventures.com",
    linkedIn: "https://linkedin.com/in/mikevolpi",
    thesis: "Investing in the cloud infrastructure of tomorrow.",
    portfolio: ["Confluent", "Wiz", "Datadog"]
  },
  {
    id: "8",
    firmName: "NEA",
    partnerName: "Tony Florence",
    matchScore: 78,
    evidenceChips: [
      "Focus: Healthcare tech",
      "Portfolio: Oscar Health",
      "Thesis: Digital health"
    ],
    email: "tony@nea.com",
    linkedIn: "https://linkedin.com/in/tonyflorence",
    thesis: "Transforming healthcare through technology and data.",
    portfolio: ["Oscar Health", "Ro", "Devoted Health"]
  },
  {
    id: "9",
    firmName: "Insight Partners",
    partnerName: "Jeff Horing",
    matchScore: 75,
    evidenceChips: [
      "Focus: ScaleUp software",
      "Portfolio: Twitter, Shopify",
      "Thesis: Growth-stage SaaS"
    ],
    email: "jeff@insightpartners.com",
    linkedIn: "https://linkedin.com/in/jeffhoring",
    thesis: "Scaling software companies to category leaders.",
    portfolio: ["Twitter", "Shopify", "HelloSign"]
  },
  {
    id: "10",
    firmName: "First Round Capital",
    partnerName: "Josh Kopelman",
    matchScore: 72,
    evidenceChips: [
      "Focus: Seed stage",
      "Portfolio: Uber, Warby Parker",
      "Thesis: Early-stage consumer"
    ],
    email: "josh@firstround.com",
    linkedIn: "https://linkedin.com/in/joshkopelman",
    thesis: "We invest at the earliest stages in visionary founders.",
    portfolio: ["Uber", "Warby Parker", "Square"]
  }
];

export const generateIntroEmail = (vc: VCMatch, companyInfo: string): string => {
  const firstName = vc.partnerName.split(' ')[0];
  const focusArea = vc.evidenceChips[0].replace('Focus: ', '').toLowerCase();
  const portfolioCompany = vc.portfolio?.[0] || 'your recent investments';
  const description = companyInfo || 'We are building a solution to transform this space';
  
  return `Subject: Introduction - Seeking Investment

Hi ${firstName},

I'm reaching out because ${vc.firmName}'s investment thesis around ${focusArea} aligns perfectly with what we're building.

${description}

Given your portfolio companies like ${portfolioCompany}, I believe we're solving a similar category-defining problem in this space.

Would love to share our deck and discuss how we're approaching this market.

Looking forward to connecting,
[Your Name]
[Your Title]
[Your Company]`;
};
