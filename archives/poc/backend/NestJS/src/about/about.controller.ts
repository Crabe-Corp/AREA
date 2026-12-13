import { Controller, Get, Req } from '@nestjs/common';
import { ApiOperation, ApiResponse, ApiTags } from '@nestjs/swagger';
import { Request } from 'express';
import { AboutService } from './about.service';
import { AboutResponseDto } from './dto/about-response.dto';

@ApiTags('Service Discovery')
@Controller()
export class AboutController {
  constructor(private readonly aboutService: AboutService) {}

  @Get(['about.json', 'about'])
  @ApiOperation({
    summary: 'Service Discovery Endpoint',
    description: 'Retourne la liste des services, actions et réactions supportés ainsi que l’heure serveur et l’IP cliente.',
  })
  @ApiResponse({
    status: 200,
    description: 'Spécification /about.json standard AREA',
    type: AboutResponseDto,
  })
  getAbout(@Req() req: Request): AboutResponseDto {
    const ip = req.ip || req.socket.remoteAddress || '127.0.0.1';
    return this.aboutService.getAbout(ip);
  }
}
