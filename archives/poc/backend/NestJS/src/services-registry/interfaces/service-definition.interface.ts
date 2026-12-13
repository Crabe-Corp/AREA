export interface ParameterDefinition {
  name: string;
  description: string;
  type: 'string' | 'number' | 'boolean' | 'json';
  required: boolean;
  example?: any;
}

export interface OutputKeyDefinition {
  key: string;
  description: string;
  type: 'string' | 'number' | 'boolean' | 'json';
  example?: any;
}

export interface ActionDefinition {
  name: string;
  description: string;
  parameters?: ParameterDefinition[];
  outputs: OutputKeyDefinition[];
}

export interface ReactionDefinition {
  name: string;
  description: string;
  parameters: ParameterDefinition[];
  outputs?: OutputKeyDefinition[];
}

export interface ServiceDefinition {
  name: string;
  description?: string;
  actions: ActionDefinition[];
  reactions: ReactionDefinition[];
}
