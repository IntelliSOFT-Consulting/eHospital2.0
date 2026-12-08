# syntax=docker/dockerfile:1

### Dev Stage
FROM openmrs/openmrs-core:2.8.x-dev-amazoncorretto-17 AS dev
WORKDIR /openmrs_distro

ARG MVN_ARGS_SETTINGS="-s /usr/share/maven/ref/settings-docker.xml -U -P distro"
ARG MVN_ARGS="install"

# Copy build files
COPY pom.xml ./
COPY distro ./distro/

ARG CACHE_BUST
# Build the distro, but only deploy from the amd64 build
RUN --mount=type=secret,id=m2settings,target=/usr/share/maven/ref/settings-docker.xml if [[ "$MVN_ARGS" != "deploy" || "$(arch)" = "x86_64" ]]; then mvn $MVN_ARGS_SETTINGS $MVN_ARGS; else mvn $MVN_ARGS_SETTINGS install; fi

RUN cp /openmrs_distro/distro/target/sdk-distro/web/openmrs_core/openmrs.war /openmrs/distribution/openmrs_core/

RUN cp /openmrs_distro/distro/target/sdk-distro/web/openmrs-distro.properties /openmrs/distribution/
RUN cp -R /openmrs_distro/distro/target/sdk-distro/web/openmrs_modules /openmrs/distribution/openmrs_modules/
RUN cp -R /openmrs_distro/distro/target/sdk-distro/web/openmrs_owas /openmrs/distribution/openmrs_owas/
RUN cp -R /openmrs_distro/distro/target/sdk-distro/web/openmrs_config /openmrs/distribution/openmrs_config/

# Clean up after copying needed artifacts
RUN mvn $MVN_ARGS_SETTINGS clean

### Audit Log Web module (Envers change history + record-read audit), built from a pinned
### upstream commit: read auditing (openmrs-module-auditlogweb #52) is not in a release yet.
FROM --platform=$BUILDPLATFORM maven:3.9-eclipse-temurin-8 AS auditlogweb
ADD https://github.com/openmrs/openmrs-module-auditlogweb.git#5a5a5d56142640dce1ba0c07631480c8cb7701e4 /build
WORKDIR /build
RUN --mount=type=cache,target=/root/.m2 mvn -B -DskipTests clean package

### Run Stage
# Replace 'nightly' with the exact version of openmrs-core built for production (if available)
FROM openmrs/openmrs-core:2.8.x-amazoncorretto-17

# The upstream startup-init.sh quotes cleanup globs, which prevents stale
# files in persistent OpenMRS data directories from being removed.
RUN sed -i \
  -e 's#rm -fR "${OMRS_MODULES_DIR:?}/\*"#rm -fR "${OMRS_MODULES_DIR:?}/"*#' \
  -e 's#rm -fR "${OMRS_OWA_DIR:?}/\*"#rm -fR "${OMRS_OWA_DIR:?}/"*#' \
  -e 's#rm -fR "${OMRS_CONFIG_DIR:?}/\*"#rm -fR "${OMRS_CONFIG_DIR:?}/"*#' \
  -e 's#rm -fR "${OMRS_FRONTEND_DIR:?}/\*"#rm -fR "${OMRS_FRONTEND_DIR:?}/"*#' \
  /openmrs/startup-init.sh

# Do not copy the war if using the correct openmrs-core image version
COPY --from=dev /openmrs/distribution/openmrs_core/openmrs.war /openmrs/distribution/openmrs_core/

COPY --from=dev /openmrs/distribution/openmrs-distro.properties /openmrs/distribution/
COPY --from=dev /openmrs/distribution/openmrs_modules /openmrs/distribution/openmrs_modules
COPY --from=auditlogweb /build/omod/target/auditlogweb-*.omod /openmrs/distribution/openmrs_modules/
COPY --from=dev /openmrs/distribution/openmrs_owas /openmrs/distribution/openmrs_owas
COPY --from=dev  /openmrs/distribution/openmrs_config /openmrs/distribution/openmrs_config
