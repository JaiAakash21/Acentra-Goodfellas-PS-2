export interface Evidence {
  taskId?: string;
  sourceDocument: string;
  sourcePage?: string;
  extractionConfidence?: number;
  verbatimCitation?: string;
  validationStatus?: string;
  groundedDetails?: string;
}
