import com.cloudbees.jenkins.GitHubPushTrigger
import hudson.plugins.git.BranchSpec
import hudson.plugins.git.GitSCM
import hudson.plugins.git.UserRemoteConfig
import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def jenkins = Jenkins.get()
def name = 'KerjaYuk-Deploy'
if (jenkins.getItem(name) == null) {
    def job = jenkins.createProject(WorkflowJob.class, name)
    def remote = new UserRemoteConfig('https://github.com/PasyaAyy/KerjaYuk.git', null, null, null)
    def scm = new GitSCM([remote], [new BranchSpec('*/main')], null, null, [])
    def definition = new CpsScmFlowDefinition(scm, 'Jenkinsfile')
    definition.setLightweight(true)
    job.setDefinition(definition)
    job.addTrigger(new GitHubPushTrigger())
    job.setDescription('Release KerjaYuk dari main. Dipicu GitHub push webhook.')
    job.save()
}
