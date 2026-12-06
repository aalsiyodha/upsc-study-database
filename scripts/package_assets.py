"""Refresh resource hashes after all enrichment; no automatic public redistribution."""
import hashlib,json,os
from build_release import OUT
from consolidate_candidate import index
def main():
    revision=os.environ.get('GITHUB_SHA','local')
    manifest=json.loads((OUT/'manifest.json').read_text())
    manifest['dataset_revision']=revision
    manifest['relationship_schema_version']=1
    manifest['publication_status']='candidate_review_required'
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    index()
    resources=json.loads((OUT/'resources.json').read_text())
    resources['dataset_revision']=revision
    for name,entry in resources['resources'].items():
        assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==entry['sha256']
    (OUT/'resources.json').write_text(json.dumps(resources,indent=2)+'\n')
    print('ASSET_VALIDATION_OK',revision,len(resources['resources']))
if __name__=='__main__':main()
