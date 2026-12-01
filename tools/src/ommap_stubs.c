/*
 * Replacement for the prebuilt (VC6-era) pakd.lib / jpeg6d.lib that ship
 * next to code/tools/ommap.  The compiler only uses them to read files out
 * of .pk3 archives and to decode .jpg editor images.  For the free asset kit
 * every source asset is a loose .tga file on disk, so these are not needed.
 */
#include <windows.h>
#include <stdlib.h>
#include <string.h>

void WINAPI InitPakFile(const char *pBasePath, const char *pName)
{
    (void)pBasePath;
    (void)pName;
}

int PakLoadAnyFile(const char *filename, void **bufferptr)
{
    (void)filename;
    *bufferptr = NULL;
    return -1;
}

/* Return a flat grey 8x8 image instead of decoding JPEG data. */
void LoadJPGBuff(unsigned char *fbuffer, unsigned char **pic, int *width, int *height)
{
    (void)fbuffer;
    *width  = 8;
    *height = 8;
    *pic    = (unsigned char *)malloc(8 * 8 * 4);
    memset(*pic, 128, 8 * 8 * 4);
}
