import { Upload } from "lucide-react";
import { useState } from "react";

interface FileUploadProps {
  onFileSelect: (file: File | null) => void;
}

export const FileUpload = ({ onFileSelect }: FileUploadProps) => {
  const [fileName, setFileName] = useState<string>("");

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    if (file) {
      setFileName(file.name);
      onFileSelect(file);
    }
  };

  return (
    <div className="relative">
      <input
        type="file"
        accept=".pdf"
        onChange={handleFileChange}
        className="hidden"
        id="deck-upload"
      />
      <label
        htmlFor="deck-upload"
        className="flex items-center justify-center gap-3 px-6 py-4 border-2 border-dashed border-border rounded-2xl cursor-pointer bg-card/50 backdrop-blur-sm hover:border-primary hover:bg-card transition-all duration-300 shadow-soft"
      >
        <Upload className="h-5 w-5 text-muted-foreground" />
        <span className="text-sm font-medium text-foreground">
          {fileName || "Upload your deck (PDF)"}
        </span>
      </label>
    </div>
  );
};
