import { Injectable } from '@nestjs/common';
import { ServiceRegistry } from '../services-registry/registry.service';
import { AboutResponseDto } from './dto/about-response.dto';

@Injectable()
export class AboutService {
  constructor(private readonly serviceRegistry: ServiceRegistry) {}

  getAbout(clientIp: string): AboutResponseDto {
    const services = this.serviceRegistry.getAllServices().map((svc) => ({
      name: svc.name,
      actions: svc.actions.map((act) => ({
        name: act.name,
        description: act.description,
      })),
      reactions: svc.reactions.map((react) => ({
        name: react.name,
        description: react.description,
      })),
    }));

    // Normalisation de l'IP cliente
    const normalizedIp = clientIp.replace(/^.*:/, '') || '127.0.0.1';

    return {
      client: {
        host: normalizedIp,
      },
      server: {
        current_time: Math.floor(Date.now() / 1000),
        services,
      },
    };
  }
}
