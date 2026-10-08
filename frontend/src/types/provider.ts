export interface Provider {
  id: string;
  name: string;
  specialty: string;
  facility?: string;
  location?: string;
  languages?: string[];
  compatibility?: number;
  phone?: string;
  availability?: string;
  disclaimer?: string;
  inNetwork?: boolean;
  rating?: number;
}
