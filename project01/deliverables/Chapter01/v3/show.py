bpy.context.view_layer.update()
if 'draft' in sys.argv:
 for k,c in views.items():render(c,'draft_'+k,832,624,4)
else:
 exec((P/'finish.py').read_text(encoding='utf8'))
