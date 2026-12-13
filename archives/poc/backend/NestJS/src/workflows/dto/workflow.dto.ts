import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import { Type } from 'class-transformer';
import {
  IsArray,
  IsEnum,
  IsNotEmpty,
  IsObject,
  IsOptional,
  IsString,
  ValidateNested,
} from 'class-validator';

export class TriggerDto {
  @ApiProperty({ example: 'google' })
  @IsString()
  @IsNotEmpty()
  service: string;

  @ApiProperty({ example: 'new_email_received' })
  @IsString()
  @IsNotEmpty()
  action: string;

  @ApiPropertyOptional({ example: { filter_label: 'INBOX' } })
  @IsObject()
  @IsOptional()
  parameters?: Record<string, any>;
}

export class ReactionNodeDto {
  @ApiProperty({ example: 'node_1' })
  @IsString()
  @IsNotEmpty()
  id: string;

  @ApiProperty({ example: 'discord' })
  @IsString()
  @IsNotEmpty()
  service: string;

  @ApiProperty({ example: 'send_channel_message' })
  @IsString()
  @IsNotEmpty()
  reaction: string;

  @ApiProperty({ example: { channel_id: '12345', content: 'Nouveau mail de {{ trigger.from }} : {{ trigger.subject }}' } })
  @IsObject()
  parameters: Record<string, any>;
}

export class ConditionDto {
  @ApiProperty({ example: '{{ trigger.subject }}' })
  @IsString()
  @IsNotEmpty()
  left_operand: string;

  @ApiProperty({
    enum: ['equals', 'not_equals', 'contains', 'not_contains', 'greater_than', 'less_than', 'is_empty', 'is_not_empty'],
    example: 'contains',
  })
  @IsEnum(['equals', 'not_equals', 'contains', 'not_contains', 'greater_than', 'less_than', 'is_empty', 'is_not_empty'])
  operator: 'equals' | 'not_equals' | 'contains' | 'not_contains' | 'greater_than' | 'less_than' | 'is_empty' | 'is_not_empty';

  @ApiPropertyOptional({ example: 'Urgent' })
  @IsOptional()
  right_operand?: any;
}

export class ConditionNodeDto {
  @ApiProperty({ example: 'cond_1' })
  @IsString()
  @IsNotEmpty()
  id: string;

  @ApiProperty({ type: ConditionDto })
  @ValidateNested()
  @Type(() => ConditionDto)
  condition: ConditionDto;

  @ApiProperty({ type: [ReactionNodeDto], description: 'Branche exécutée si condition vraie (terminale)' })
  @IsArray()
  @ValidateNested({ each: true })
  @Type(() => ReactionNodeDto)
  then_reactions: ReactionNodeDto[];

  @ApiPropertyOptional({ type: [ReactionNodeDto], description: 'Branche exécutée si condition fausse (terminale)' })
  @IsArray()
  @IsOptional()
  @ValidateNested({ each: true })
  @Type(() => ReactionNodeDto)
  else_reactions?: ReactionNodeDto[];
}

export class CreateWorkflowDto {
  @ApiProperty({ example: 'Notification Mail Urgent E2E' })
  @IsString()
  @IsNotEmpty()
  name: string;

  @ApiPropertyOptional({ example: 'Workflow avec trigger Google, 1 condition, et REActions multiples' })
  @IsString()
  @IsOptional()
  description?: string;

  @ApiProperty({ type: TriggerDto })
  @ValidateNested()
  @Type(() => TriggerDto)
  trigger: TriggerDto;

  @ApiPropertyOptional({ type: [ReactionNodeDto], description: 'Chaîne linéaire de réactions préalables' })
  @IsArray()
  @IsOptional()
  @ValidateNested({ each: true })
  @Type(() => ReactionNodeDto)
  linear_reactions?: ReactionNodeDto[];

  @ApiPropertyOptional({ type: ConditionNodeDto, description: 'Au maximum 1 nœud conditionnel non imbriqué' })
  @IsOptional()
  @ValidateNested()
  @Type(() => ConditionNodeDto)
  condition_node?: ConditionNodeDto;
}

export class TriggerExecutionDto {
  @ApiProperty({
    example: {
      from: 'lucas@epitech.eu',
      subject: 'Urgent: Soutenance Milestone 1',
      body: 'Merci de valider le POC NestJS dès aujourd’hui.',
    },
  })
  @IsObject()
  payload: Record<string, any>;
}
