import io
import pytest
from ch16_metrics.metric_logger import CsvSink,FIELDS

def row(seq=1,epoch=0,detail='{}',producer='mission'):
    r=dict.fromkeys(FIELDS,'')
    r.update(mission_id='m',epoch=epoch,producer=producer,event_seq=seq,detail=detail)
    return r

@pytest.mark.parametrize('case,rows,counter',[
    ('normal',[row(),row(2),row(producer='status'),row(producer='status')],None),
    ('duplicate',[row(),row(detail='{"changed":true}')],'duplicate'),
    ('gap',[row(),row(3)],'gap'),
    ('wrong-epoch',[row(),row(1,1)],'wrong_epoch'),
    ('io-failure',[row()],'io_error'),
])
def test_contract(tmp_path,case,rows,counter):
    class Broken(io.StringIO):
        def write(self,*a):
            raise OSError('fixture IO failure')
    sink=CsvSink(tmp_path/'events.csv',stream=Broken() if case=='io-failure' else None)
    for r in rows:
        sink.add(r)
    result=sink.close()
    assert result['verdict']==('PASS' if counter is None else 'FAIL')
    if counter:
        assert result[counter]>0
    else:
        assert result['received']==result['written']==4 and result['flush']

def test_exclusive_create(tmp_path):
    p=tmp_path/'events.csv';p.write_text('original')
    with pytest.raises(FileExistsError):
        CsvSink(p)
    assert p.read_text()=='original'
