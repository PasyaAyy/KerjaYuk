pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        timeout(time: 30, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    def revision = checkout scm
                    env.IMAGE_TAG = "build-${env.BUILD_NUMBER}-${revision.GIT_COMMIT.take(8)}"
                    env.RELEASE_MAIN = 'false'
                    if (env.JOB_NAME == 'KerjaYuk-Deploy') {
                        if (revision.GIT_BRANCH != 'origin/main') {
                            error('KerjaYuk-Deploy harus checkout origin/main.')
                        }
                        env.RELEASE_MAIN = 'true'
                    }
                }
            }
        }

        stage('Test') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --disable-pip-version-check -r requirements-dev.txt
                    .venv/bin/python -m ruff check app tests migrations tools
                    .venv/bin/python -m pytest -q --junitxml=junit.xml
                    .venv/bin/python tools/build_report.py
                '''
                archiveArtifacts artifacts: 'docs/laporan.pdf', fingerprint: true
            }
            post {
                always {
                    junit testResults: 'junit.xml', allowEmptyResults: true
                }
            }
        }

        stage('Build Image') {
            steps {
                sh '''
                    docker build -t "kerjayuk-api:$IMAGE_TAG" .
                    docker build -f nginx/Dockerfile -t "kerjayuk-nginx:$IMAGE_TAG" .
                '''
            }
        }

        stage('Push Image') {
            when { environment name: 'RELEASE_MAIN', value: 'true' }
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-credentials',
                    usernameVariable: 'DOCKERHUB_USER',
                    passwordVariable: 'DOCKERHUB_TOKEN'
                )]) {
                    script { env.DOCKERHUB_NAMESPACE = env.DOCKERHUB_USER }
                    sh '''
                        set +x
                        export DOCKER_CONFIG="$(mktemp -d)"
                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT
                        printf '%s' "$DOCKERHUB_TOKEN" | docker login --username "$DOCKERHUB_USER" --password-stdin
                        for image in kerjayuk-api kerjayuk-nginx; do
                            docker tag "$image:$IMAGE_TAG" "$DOCKERHUB_NAMESPACE/$image:$IMAGE_TAG"
                            docker tag "$image:$IMAGE_TAG" "$DOCKERHUB_NAMESPACE/$image:latest"
                            docker push "$DOCKERHUB_NAMESPACE/$image:$IMAGE_TAG"
                            docker push "$DOCKERHUB_NAMESPACE/$image:latest"
                        done
                    '''
                }
            }
        }

        stage('Deploy') {
            when { environment name: 'RELEASE_MAIN', value: 'true' }
            steps {
                withCredentials([file(credentialsId: 'kerjayuk-deploy-env', variable: 'DEPLOY_ENV')]) {
                    sh '''
                        docker compose --env-file "$DEPLOY_ENV" -f compose.yaml -f compose.deploy.yaml pull api nginx
                        docker compose --env-file "$DEPLOY_ENV" -f compose.yaml -f compose.deploy.yaml up -d --no-build --wait --wait-timeout 120 db api nginx
                        docker compose --env-file "$DEPLOY_ENV" -f compose.yaml -f compose.deploy.yaml ps db api nginx
                    '''
                }
            }
        }

        stage('Smoke Test') {
            when { environment name: 'RELEASE_MAIN', value: 'true' }
            steps {
                sh '''
                    code=$(curl --silent --show-error --max-time 10 --output health.json --write-out '%{http_code}' http://nginx/health)
                    printf 'GET /health -> HTTP %s\\n' "$code"
                    cat health.json
                    test "$code" = 200
                '''
            }
        }
    }

    post {
        success {
            echo "Pipeline sukses untuk ${env.IMAGE_TAG}. Release main: ${env.RELEASE_MAIN}."
        }
        failure {
            echo 'Pipeline gagal. Buka Console Output pada stage yang merah.'
        }
        always {
            deleteDir()
        }
    }
}
