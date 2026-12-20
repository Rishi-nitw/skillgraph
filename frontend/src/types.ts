export interface User {
  user_id: string;
  email: string;
  full_name: string;
  target_role?: string;
  hours_per_week?: number;
  experience_level?: string;
  bio?: string;
  onboarding_complete?: boolean;
}

export interface ModeInfo {
  badges: {
    storage: string;
    db: string;
    ai: string;
    auth: string;
  };
  aws_region: string;
  bedrock_model_id: string;
  cloudwatch_log_group: string;
}

export interface GapSkill {
  skill: string;
  category: string;
  importance: string;
  importance_weight: number;
  required_proficiency: number;
  current_proficiency: number;
  gap: number;
  evidence_status: string;
  evidence_multiplier: number;
  effective_coverage: number;
  weighted_contribution: number;
  status: string;
  priority_score: number;
  reason: string;
  source_type: string;
}

export interface SkillRoiRow {
  skill: string;
  importance: string;
  status: string;
  delta_verified: number;
  delta_demonstrated: number;
  est_hours: number;
  points_per_hour: number;
  rank: number;
}

export interface SkillRoiResponse {
  analysis_id: string;
  current_score: number;
  max_possible_if_all_verified: number;
  roi: SkillRoiRow[];
}
