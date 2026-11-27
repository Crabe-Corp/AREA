import { ApiProperty } from '@nestjs/swagger';

export class ActionParamDto {
  @ApiProperty({ example: 'filter_label' })
  name: string;

  @ApiProperty({ example: 'Label optionnel' })
  description: string;
}

export class ActionItemDto {
  @ApiProperty({ example: 'new_email_received' })
  name: string;

  @ApiProperty({ example: 'Déclenché lors de la réception d’un nouvel e-mail' })
  description: string;
}

export class ReactionItemDto {
  @ApiProperty({ example: 'send_channel_message' })
  name: string;

  @ApiProperty({ example: 'Poster un message dans un canal Discord' })
  description: string;
}

export class ServiceItemDto {
  @ApiProperty({ example: 'google' })
  name: string;

  @ApiProperty({ type: [ActionItemDto] })
  actions: ActionItemDto[];

  @ApiProperty({ type: [ReactionItemDto] })
  reactions: ReactionItemDto[];
}

export class ClientInfoDto {
  @ApiProperty({ example: '127.0.0.1' })
  host: string;
}

export class ServerInfoDto {
  @ApiProperty({ example: 1700000000 })
  current_time: number;

  @ApiProperty({ type: [ServiceItemDto] })
  services: ServiceItemDto[];
}

export class AboutResponseDto {
  @ApiProperty({ type: ClientInfoDto })
  client: ClientInfoDto;

  @ApiProperty({ type: ServerInfoDto })
  server: ServerInfoDto;
}
