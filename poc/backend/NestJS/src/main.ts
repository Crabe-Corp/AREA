import { ValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);

  // Validation globale des DTOs
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      transform: true,
      forbidNonWhitelisted: false,
    }),
  );

  // Configuration Swagger / OpenAPI v3
  const config = new DocumentBuilder()
    .setTitle('AREA Application Server API (POC NestJS)')
    .setDescription(
      'Spécification OpenAPI v3 pour le moteur AREA Tek3.\n' +
      'Valide les hypothèses : Contrat OpenAPI, Service Discovery /about.json, Moteur linéaire/conditionnel (≥ 4 REActions) et Interpolation sécurisée.',
    )
    .setVersion('1.0.0')
    .addTag('Service Discovery', 'Endpoints de découverte dynamique des services')
    .addTag('Workflows', 'Gestion et exécution des chaînes Actions / REActions')
    .build();

  const document = SwaggerModule.createDocument(app, config);
  SwaggerModule.setup('api-docs', app, document);

  // Export JSON OpenAPI accessible directement
  app.getHttpAdapter().get('/api-docs-json', (req, res) => {
    res.json(document);
  });

  const port = process.env.PORT || 8080;
  await app.listen(port);
  console.log(`\n POC NestJS démarré avec succès !`);
  console.log(` URL API : http://localhost:${port}`);
  console.log(` Documentation Swagger UI : http://localhost:${port}/api-docs`);
  console.log(` Spécification OpenAPI v3 (JSON) : http://localhost:${port}/api-docs-json`);
  console.log(` Service Discovery : http://localhost:${port}/about.json\n`);
}

bootstrap();
