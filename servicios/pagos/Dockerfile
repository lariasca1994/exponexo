# ==============================================================================
# Dockerfile: pagos (Spring Boot 4.1 + Java 25)
# Multi-stage build with Temurin 25 JRE
# ==============================================================================
FROM maven:3.9.16-eclipse-temurin-25 AS builder

WORKDIR /build

# Cache maven dependencies
COPY pom.xml .
RUN mvn dependency:go-offline -B

# Copy source code and build runnable fat jar
COPY src ./src
RUN mvn clean package -DskipTests -B

# ==============================================================================
# Runner stage
# ==============================================================================
FROM eclipse-temurin:25-jre-jammy AS runner

ENV PORT=8002 \
    SPRING_PROFILES_ACTIVE=produccion

WORKDIR /app

# Non-root user (la carpeta /app queda suya; el jar llega con su dueño en la misma capa)
RUN groupadd -r spring && useradd -r -g spring spring && chown spring:spring /app

# Copy jar from builder stage. --chown evita un "RUN chown -R" posterior, que duplicaba el jar en otra
# capa (~68 MB más en Artifact Registry, cuyo cupo gratis es de 0,5 GB para todos los proyectos).
COPY --from=builder --chown=spring:spring /build/target/*.jar app.jar

USER spring

EXPOSE 8002

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -f http://127.0.0.1:8002/actuator/health || exit 1

ENTRYPOINT ["java", "-XX:+UseG1GC", "-XX:MaxRAMPercentage=75.0", "-Djava.security.egd=file:/dev/./urandom", "-jar", "app.jar"]
