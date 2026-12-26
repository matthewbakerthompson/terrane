// Terrane in your own Azure: one container app at one https address.
// README.md beside this file has the steps before and after.

@description('Where it runs.')
param location string = resourceGroup().location

@description('A short name for what is made here: lower-case letters, digits and hyphens.')
@minLength(3)
@maxLength(20)
param name string = 'terrane'

@description('The image, as registry.azurecr.io/terrane:1.')
param image string

@description('The Azure Container Registry the image is in, in this resource group.')
param registry string

@description('The https address of the git repository that holds the estate.')
param estateRepository string

@description('The folder of the estate in the repository, when it is not the whole of it.')
param estateFolder string = '.'

@description('How a proposal is sent for approval.')
@allowed(['azure', 'github', 'none'])
param submit string = 'azure'

@description('A token that reads the repository, pushes a branch and opens a pull request, and merges nothing.')
@secure()
param gitToken string

@description('The client id of the Entra app registration people sign in to.')
param clientId string

@description('A client secret of the same registration, for the browser sign-in.')
@secure()
param clientSecret string

@description('What a token may have been issued for, separated by spaces: the registration\'s Application ID URIs.')
param audiences string = 'api://${clientId}'

@description('The scope the registration exposes.')
param scope string = 'access_as_user'

@description('A host name of your own, once it is bound to the app; empty for the one Azure gives.')
param customHost string = ''

@description('The resource id of the certificate customHost is bound with.')
param customCertificate string = ''

@description('Whether the canvas is served. Only once the sign-in below exists: the server takes the name a request carries for who it is, so before that anyone could give one.')
param canvas bool = false

var tenant = subscription().tenantId
var suffix = uniqueString(resourceGroup().id, name)
var host = empty(customHost) ? '${name}.${environment.properties.defaultDomain}' : customHost

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${name}-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${name}-env'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

// Diagrams people are working on and proposals not sent yet, kept when the
// container restarts.
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: take('st${replace(name, '-', '')}${suffix}', 24)
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
  }

  resource files 'fileServices' = {
    name: 'default'

    resource share 'shares' = {
      name: 'terrane'
      properties: { shareQuota: 5 }
    }
  }
}

resource drafts 'Microsoft.App/managedEnvironments/storages@2024-03-01' = {
  parent: environment
  name: 'drafts'
  properties: {
    azureFile: {
      accountName: storage.name
      accountKey: storage.listKeys().keys[0].value
      shareName: storage::files::share.name
      accessMode: 'ReadWrite'
    }
  }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${name}-id'
  location: location
}

resource images 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = {
  name: registry
}

resource mayPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(images.id, identity.id, 'AcrPull')
  scope: images
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
  }
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: name
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${identity.id}': {} }
  }
  dependsOn: [mayPull]
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8080
        allowInsecure: false
        // Said again on every deployment, or the name is taken off.
        customDomains: empty(customHost) ? [] : [
          { name: customHost, bindingType: 'SniEnabled', certificateId: customCertificate }
        ]
      }
      registries: [
        { server: images.properties.loginServer, identity: identity.id }
      ]
      secrets: [
        { name: 'git-token', value: gitToken }
        { name: 'client-secret', value: clientSecret }
      ]
    }
    template: {
      containers: [
        {
          name: 'terrane'
          image: image
          resources: { cpu: json('1.0'), memory: '2Gi' }
          env: [
            { name: 'ESTATE_REPOSITORY', value: estateRepository }
            { name: 'ESTATE_FOLDER', value: estateFolder }
            { name: 'PUBLIC_URL', value: 'https://${host}' }
            { name: 'TENANT_ID', value: tenant }
            { name: 'AUDIENCES', value: '${audiences} ${clientId}' }
            { name: 'SCOPE', value: scope }
            { name: 'SUBMIT', value: submit }
            { name: 'GIT_TOKEN', secretRef: 'git-token' }
            { name: 'CANVAS', value: string(canvas) }
            // A new secret alone starts no new container, and the old one
            // goes on with the token that expired. This changes with it.
            { name: 'SECRETS', value: uniqueString(gitToken, clientSecret) }
          ]
          volumeMounts: [
            { volumeName: 'drafts', mountPath: '/data' }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: { path: '/healthz', port: 8080 }
              initialDelaySeconds: 5
              periodSeconds: 24
              failureThreshold: 10
            }
            {
              type: 'Liveness'
              httpGet: { path: '/healthz', port: 8080 }
              periodSeconds: 30
            }
          ]
        }
      ]
      volumes: [
        {
          name: 'drafts'
          storageType: 'AzureFile'
          storageName: drafts.name
          mountOptions: 'uid=10001,gid=10001,dir_mode=0700,file_mode=0600'
        }
      ]
      // One, and always up: two would each hold the diagram a person is on,
      // and one asleep answers its first caller after the caller gave up.
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
}

// The browser's sign-in, for the canvas. The assistants' address is left out
// of it: the server checks their tokens itself.
resource signIn 'Microsoft.App/containerApps/authConfigs@2024-03-01' = {
  parent: app
  name: 'current'
  properties: {
    platform: { enabled: true }
    globalValidation: {
      unauthenticatedClientAction: 'RedirectToLoginPage'
      redirectToProvider: 'azureactivedirectory'
      excludedPaths: [
        '/mcp'
        '/healthz'
        '/.well-known/oauth-protected-resource'
        '/.well-known/oauth-protected-resource/mcp'
      ]
    }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          clientId: clientId
          clientSecretSettingName: 'client-secret'
          openIdIssuer: '${az.environment().authentication.loginEndpoint}${tenant}/v2.0'
        }
        validation: {
          allowedAudiences: concat([clientId], split(audiences, ' '))
          // This registration's own sign-in, and no other application's
          // token: that one has no person behind it.
          defaultAuthorizationPolicy: { allowedApplications: [clientId] }
        }
      }
    }
  }
}

output url string = 'https://${host}'
output assistants string = 'https://${host}/mcp'
output signInRedirect string = 'https://${host}/.auth/login/aad/callback'
