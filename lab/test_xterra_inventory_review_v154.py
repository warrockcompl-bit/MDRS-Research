
import pytest
from xterra_inventory_review import review, safe_token


def fixture():
    row = dict(model='VID_1C6E&PID_1320&MI_01', bus='HID', **{'class':'HIDClass'}, pnp_status='OK', problem_code=0, hardware_tokens=['VID_1C6E&PID_1320'], connected_samples=2, longest_connected_run=2, first_sample=1, last_sample=2, stable=True, disappeared_after_disconnect=True, absent_at_end=True, minelab_vid=True, known_host_pid=True)
    return dict(schema=3, status='MINELAB_VID_ASSOCIATED', assessment='HOST_PID_CANDIDATE', candidates=[row], observed=[row], other_new_usb_hid_nodes_count=0, sample_counts=dict(baseline=3, connected=16, disconnected=9))


def test_candidate_not_native_link():
    assert review(fixture())['native_link_verified'] is False


@pytest.mark.parametrize('key,value', [('model','VID_1C6E&PID_1320\\serial'),('class','My personal device'),('hardware_tokens',['private']),('known_host_pid',False),('minelab_vid',False),('stable',False),('absent_at_end',False),('first_sample',-1),('connected_samples',17),('longest_connected_run',3),('problem_code',True),('bus','PCI'),('pnp_status','private')])
def test_bad_candidate(key,value):
    r=fixture(); r['candidates'][0][key]=value
    with pytest.raises(ValueError): review(r)


@pytest.mark.parametrize('value',['VID_1234&PID_ABCD','DEVICE_DESCRIPTOR_FAILURE','UNIDENTIFIED','VID_1C6E&PID_1321&COL01'])
def test_safe_tokens(value):
    assert safe_token(value)


@pytest.mark.parametrize('value',['USB\\VID_1C6E','VID_1234&private','PRIVATE_SERIAL','VID_12','VID_12345',''])
def test_unsafe_tokens(value):
    assert not safe_token(value)


def test_status_and_observed_must_match():
    for key,value in [('status','INCONCLUSIVE'),('observed',[]),('assessment','OTHER_USB_CANDIDATES'),('other_new_usb_hid_nodes_count',1)]:
        r=fixture();r[key]=value
        with pytest.raises(ValueError):review(r)


def test_unknown_candidate():
    r=fixture(); row=r['candidates'][0];row.update(model='VID_1234&PID_ABCD',minelab_vid=False,known_host_pid=False,hardware_tokens=[]);r.update(status='INCONCLUSIVE',assessment='OTHER_USB_CANDIDATES',observed=[],other_new_usb_hid_nodes_count=1)
    assert review(r)['assessment']=='OTHER_USB_CANDIDATES'


def test_no_device():
    r=fixture();r.update(status='INCONCLUSIVE',assessment='NO_NEW_USB_HID_NODES',candidates=[],observed=[])
    assert review(r)['candidate_count']==0


@pytest.mark.parametrize('status',['ERROR','PREFLIGHT_OK'])
def test_preflight(status):
    assert review(dict(schema=3,status=status,candidates=[],observed=[]))['native_link_verified'] is False


def test_private_extra_field():
    r=fixture();r['candidates'][0]['instance_id']='private'
    with pytest.raises(ValueError):review(r)
