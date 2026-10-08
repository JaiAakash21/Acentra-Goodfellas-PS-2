export interface Provider {
  id: string;
  name: string;
  specialty: string;
  facility: string;
  location: string;
  phone?: string;
  availability?: string;
  languages: string[];
  compatibility: number;
  disclaimer: string;
}
