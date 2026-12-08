const f = require(process.argv[2]);
const qs = f.pages[0].sections.flatMap(s => s.questions);
const items = qs.filter(q => /^pcl5Item/.test(q.id));
const ans = items[0].questionOptions.answers.map(a => a.concept); // index == score
const isEmpty = v => v === undefined || v === null || v === '';
function run(scores) {
  const ctx = {};
  items.forEach((q, i) => ctx[q.id] = scores[i] === null ? undefined : ans[scores[i]]);
  const out = {};
  for (const q of qs.filter(q => q.questionOptions?.calculate)) {
    const fn = new Function('isEmpty', ...Object.keys(ctx), 'return ' + q.questionOptions.calculate.calculateExpression);
    out[q.id] = fn(isEmpty, ...Object.values(ctx));
  }
  return out;
}
const YES = '1065AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA', NO = '1066AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';
const check = (name, got, exp) => { const ok = JSON.stringify(got) === JSON.stringify(exp); console.log(ok ? 'PASS' : 'FAIL', name, ok ? '' : JSON.stringify(got)); if (!ok) process.exitCode = 1; };
let r = run(Array(20).fill(4));
check('all 4', [r.pcl5Total, r.pcl5ClusterB, r.pcl5ClusterC, r.pcl5ClusterD, r.pcl5ClusterE, r.pcl5ProvisionalPtsd], [80, 20, 8, 28, 24, YES]);
r = run(Array(20).fill(0));
check('all 0', [r.pcl5Total, r.pcl5ProvisionalPtsd], [0, NO]);
const s = [1,2,3,4,0, 1,2, 3,4,0,1,2,3,4, 0,1,2,3,4,0];
r = run(s);
check('mixed', [r.pcl5Total, r.pcl5ClusterB, r.pcl5ClusterC, r.pcl5ClusterD, r.pcl5ClusterE], [40, 10, 3, 17, 10]);
check('cutoff 33 -> yes', run([...Array(16).fill(2), 1, 0, 0, 0]).pcl5ProvisionalPtsd, YES);
check('32 -> no', run([...Array(16).fill(2), 0, 0, 0, 0]).pcl5ProvisionalPtsd, NO);
const partial = Array(20).fill(4); partial[19] = null;
check('incomplete -> no flag', run(partial).pcl5ProvisionalPtsd, null);
