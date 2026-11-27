import { Test, TestingModule } from '@nestjs/testing';
import { AboutController } from './about.controller';
import { AboutService } from './about.service';
import { ServiceRegistry } from '../services-registry/registry.service';

describe('AboutController (Hypothèse Découverte Dynamique /about.json)', () => {
  let controller: AboutController;

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      controllers: [AboutController],
      providers: [AboutService, ServiceRegistry],
    }).compile();

    controller = module.get<AboutController>(AboutController);
  });

  it('devrait retourner le format exact /about.json attendu par le sujet', () => {
    const mockRequest: any = {
      ip: '192.168.1.42',
      socket: { remoteAddress: '192.168.1.42' },
    };

    const response = controller.getAbout(mockRequest);

    // 1. Structure racine
    expect(response).toHaveProperty('client');
    expect(response).toHaveProperty('server');

    // 2. Client host
    expect(response.client.host).toBe('192.168.1.42');

    // 3. Server current_time (timestamp UNIX en secondes)
    expect(typeof response.server.current_time).toBe('number');
    expect(response.server.current_time).toBeGreaterThan(1700000000);

    // 4. Services list
    expect(Array.isArray(response.server.services)).toBe(true);
    expect(response.server.services.length).toBeGreaterThanOrEqual(4);

    const google = response.server.services.find((s) => s.name === 'google');
    expect(google).toBeDefined();
    expect(google?.actions.length).toBeGreaterThanOrEqual(1);
    expect(google?.reactions.length).toBeGreaterThanOrEqual(1);
  });
});
