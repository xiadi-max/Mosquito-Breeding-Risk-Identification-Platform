from app.services.risk_algorithm import RiskPoint, analyze
from app.services.risk_service import describe_mosaic_location


def test_risk_algorithm_empty_points_has_reasonable_empty_output():
    specs,image,peak=analyze([],100,80,20,10,40,75)
    assert specs==[] and peak==0 and image.size==(100,80) and image.mode=="RGBA"
    assert image.getbbox() is None
    image.close()


def test_risk_algorithm_builds_high_hotspot_for_cluster():
    points=[RiskPoint(50+i,50+i,"积水容器") for i in range(5)]
    specs,image,peak=analyze(points,200,150,35,10,30,70)
    assert peak>0 and specs and specs[0].clustering_index>=70
    assert specs[0].clustering_level=="high"
    assert specs[0].dominant_category=="积水容器"
    assert image.mode=="RGBA"
    assert image.getchannel("A").getextrema()[1]>0
    image.close()


def test_risk_threshold_changes_hotspots_but_keeps_full_density_scale():
    points=[RiskPoint(90+i*3,70+i*2,"积水容器") for i in range(8)]
    broad,broad_image,_=analyze(points,240,180,45,10,20,70)
    narrow,narrow_image,_=analyze(points,240,180,45,10,70,90)
    assert broad and narrow and broad[0].area_px2>narrow[0].area_px2
    assert broad_image.tobytes()==narrow_image.tobytes()
    broad_image.close();narrow_image.close()


def test_hotspot_location_uses_plain_mosaic_directions():
    assert describe_mosaic_location(900,600,1000,700)=="拼接图东南部"
    assert describe_mosaic_location(500,350,1000,700)=="拼接图中部"
    assert describe_mosaic_location(100,350,1000,700)=="拼接图西部"


def test_large_mosaic_has_bounded_preview_and_native_hotspot_coordinates():
    specs,image,peak=analyze([RiskPoint(20000,10000,"container")],25220,22581,180,256,20,75)
    assert peak > 0 and specs
    assert image.size == (1600,1433)
    assert image.mode == "RGBA" and image.getchannel("A").getextrema()[1] > 0
    assert specs[0].centroid_x > 19000
    assert specs[0].centroid_y > 9000
    image.close()


def test_continuous_density_covers_roi_and_preserves_exclusion_holes():
    from shapely.geometry import box
    domain=box(20,20,280,180).difference(box(120,60,180,140))
    specs,image,peak=analyze([RiskPoint(50,50,"container")],300,200,25,10,40,75,domain=domain)
    assert peak>0 and specs
    # Cold areas still carry blue, even when below the hotspot threshold.
    r,g,b,a=image.getpixel((260,160))
    assert a>0 and b>r
    assert image.getpixel((50,50))[3] > a
    assert image.getpixel((150,100))[3] == 0
    assert image.getpixel((5,5))[3] == 0
    image.close()


def test_regional_bandwidth_creates_a_continuous_density_surface():
    points=[RiskPoint(250+i*5,250+i*3,"container") for i in range(8)]
    _,detail,_=analyze(points,1000,800,15,10,20,75)
    _,regional,_=analyze(points,1000,800,100,10,20,75)
    # Outside any detection-sized neighborhood, larger kernels still contribute density.
    assert regional.getpixel((400,350))[0] > detail.getpixel((400,350))[0]
    assert regional.getpixel((400,350))[3] > detail.getpixel((400,350))[3]
    detail.close();regional.close()
