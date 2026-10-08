export interface TimelineEvent {
  id: string;
  date: string;
  title: string;
  subtitle: string;
  status: string;
  location?: string;
  iconType?: string;
}
