// Free Base - map shaders (CC0)
// Plain wall/floor textures need no entry: the renderer and ommap build an
// implicit lightmapped shader from textures/freebase/<name>.tga.

textures/freebase/sky
{
	qer_editorimage textures/freebase/sky.tga
	surfaceparm sky
	surfaceparm noimpact
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_sun 1 0.93 0.8 190 225 50
	q3map_surfacelight 75
	skyparms - 384 -
	{
		map textures/freebase/sky_clouds.tga
		tcMod scale 2 2
		tcMod scroll 0.006 0.002
	}
}

// map 2 (Outpost): low orange sun.  Keep in sync with tools/gen/mapgen.py build_outpost().
textures/freebase/sky_dusk
{
	qer_editorimage textures/freebase/sky_dusk.tga
	surfaceparm sky
	surfaceparm noimpact
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_sun 1 0.72 0.48 170 300 24
	q3map_surfacelight 50
	skyparms - 384 -
	{
		map textures/freebase/sky_dusk_clouds.tga
		tcMod scale 2 2
		tcMod scroll 0.004 0.001
	}
}

textures/freebase/paving
{
	qer_editorimage textures/freebase/paving.tga
	{
		map textures/freebase/paving.tga
	}
	{
		map $lightmap
		blendFunc GL_DST_COLOR GL_ZERO
	}
}

textures/common/caulk
{
	qer_editorimage textures/common/caulk.tga
	surfaceparm nodraw
	surfaceparm nolightmap
}

textures/common/clip
{
	qer_editorimage textures/common/clip.tga
	surfaceparm nodraw
	surfaceparm nolightmap
	surfaceparm nonsolid
	surfaceparm trans
	surfaceparm playerclip
}

// brush entities (triggers): not drawn, not lit, still a solid volume for touch tests
textures/common/trigger
{
	qer_editorimage textures/common/trigger.tga
	qer_trans 0.5
	surfaceparm nodraw
	surfaceparm nolightmap
	surfaceparm nomarks
	surfaceparm trans
}
