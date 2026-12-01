"""
Tests for LivingAPI.

This tests the Python and Java implementations of the LivingAPI as well as
direct access via the gateway.

To run the tests, :mod:`pytest` is required. For rerunning flaky tests the
package ``pytest-rerunfailures`` is used.
"""

import textwrap, re, json

import pytest

from conftest import *


def lines(text):
	return [line.strip() for line in text.splitlines(False) if line.strip()]


###
### Tests
###

def test_user(handler):
	"""
	Check attributes of the logged in user (i.e. ``globals.user``).
	"""
	u = user()

	# Check that the logged in user is the user we've used to log in
	vt = handler.make_viewtemplate(
		identifier="livingapi_user_email",
		source="<?print globals.user.email?>",
	)

	assert u == handler.renders(person_app_id(), template=vt.identifier)

	# Check that the account name is part of the user ``repr`` output
	vt = handler.make_viewtemplate(
		identifier="livingapi_user_repr",
		source="<?print repr(globals.user)?>",
	)

	assert f" email='{u}'" in handler.renders(person_app_id(), template=vt.identifier)

	# Check the color scheme (an enum, dumped as its string value)
	vt = handler.make_viewtemplate(
		identifier="livingapi_user_colorscheme",
		source="<?print globals.user.colorscheme?>",
	)

	assert "auto" == handler.renders(person_app_id(), template=vt.identifier)


def test_global_hostname(handler):
	"""
	Check that ``globals.hostname`` is the host we're talking to.
	"""

	vt = handler.make_viewtemplate(
		identifier="test_livingapi_global_hostname",
		source="""
			<?print repr(globals.hostname)?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = repr(hostname())
	assert lines(output) == lines(expected)


def test_global_mode(handler, config_data):
	"""
	Check that ``globals.mode`` behaves correctly.
	"""

	source = "<?print globals.mode?>"

	vt_list = handler.make_viewtemplate(
		identifier="test_livingapi_global_mode_list",
		source=source,
		type=la.ViewTemplateConfig.Type.LIST,
	)

	output = handler.renders(person_app_id(), template=vt_list.identifier)
	assert output == "view/list"

	vt_detail = handler.make_viewtemplate(
		identifier="test_livingapi_global_mode_detail",
		source=source,
		type=la.ViewTemplateConfig.Type.DETAIL,
	)

	output = handler.renders(person_app_id(), config_data.persons.ae.id, template=vt_detail.identifier)
	assert output == "view/detail"

	vt_support = handler.make_viewtemplate(
		identifier="test_livingapi_global_mode_support",
		source=source,
		type=la.ViewTemplateConfig.Type.SUPPORT,
	)

	output = handler.renders(person_app_id(), template=vt_support.identifier)
	assert output == "view/support"


def test_global_datasources(handler, config_data):
	"""
	Check that ``globals.datasources`` works.
	"""

	# Check that the logged in user is the user we've used to log in
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
		),
		la.DataSourceConfig(
			identifier="fieldsofactivity",
			app=config_data.apps.fields,
		),
		identifier="test_livingapi_global_datasources",
		source="""
			<?print len(globals.datasources)?>
			<?print "persons" in globals.datasources?>
			<?print "fieldsofactivity" in globals.datasources?>
			<?print globals.d_persons.app.id?>
			<?print globals.d_fieldsofactivity.app.id?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		2
		True
		True
		{person_app_id()}
		{fields_app_id()}
	"""
	assert lines(output) == lines(expected)


def test_app_attributes(handler):
	"""
	Check that the variable ``app`` points to the correct app.
	"""
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_app_attributes",
		source="""
			<?print app.id?>
			<?print app.name?>
		""",
	)
	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		{person_app_id()}
		LA-Demo: Persons (ORI)
	"""
	assert lines(output) == lines(expected)


def test_file_attributes(handler):
	"""
	Check various attributes of ``File`` objects.
	"""

	vt = handler.make_viewtemplate(
		identifier="test_livingapi_file_attributes",
		source="""
			<?code icon = app.iconlarge or app.iconsmall?>
			id=<?print isinstance(icon.id, str)?>
			internalid=<?print isinstance(icon.internalid, str)?>
			url=<?print "/files/" in icon.url?>
			filename=<?print icon.filename.endswith([".gif", ".png", ".jpg", ".jpeg"])?>
			mimetype=<?print icon.mimetype in {"image/gif", "image/png", "image/jpeg"}?>
			width=<?print icon.width > 0?>
			height=<?print icon.height > 0?>
			duration=<?print icon.duration is None?>
			geo=<?print icon.geo is None?>
			size=<?print icon.size > 0?>
			archive=<?print icon.archive is None?>
			archive_url=<?print icon.url == icon.archive_url?>
			createdat=<?print isinstance(icon.createdat, datetime)?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		id=True
		internalid=True
		url=True
		filename=True
		mimetype=True
		width=True
		height=True
		duration=True
		geo=True
		size=True
		archive=True
		archive_url=True
		createdat=True
	"""

	assert lines(output) == lines(expected)


def test_datasources(handler, config_data):
	"""
	Check that the datasources have the identifiers we expect.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
		),
		la.DataSourceConfig(
			identifier="fieldsofactivity",
			app=config_data.apps.fields,
		),
		identifier="test_livingapi_datasources",
		source="""
			<?for identifier in sorted(datasources)?>
				<?print identifier?>
			<?end for?>
		""",
	)
	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		fieldsofactivity
		persons
	"""
	assert lines(output) == lines(expected)


def test_output_all_records(handler, config_data):
	"""
	Output all records from all datasources.

	This checks that we don't get any exceptions.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
		),
		la.DataSourceConfig(
			identifier="fieldsofactivity",
			app=config_data.apps.fields,
		),
		identifier="test_livingapi_output_all_records",
		source="""
			<?for ds in datasources.values()?>
				Datasource/ID: <?print ds.identifier?>
				<?if ds.app is not None and ds.app.records is not None?>
					Datasource/App: <?print ds.app?>
					<?for r in ds.app.records.values()?>
						Record/ID: <?print r.id?>
						Record/Created at: <?print r.createdat?>
						Record/Created by: <?print r.createdby?>
						Record/Updated at: <?print r.updatedat?>
						Record/Updated by: <?print r.updatedby?>
						Record/Update count: <?print r.updatecount?>
						<?for f in r.fields.values()?>
							Record/<?print f.control.identifier?>: <?print repr(f.value)?>
						<?end for?>
					<?end for?>
				<?end if?>
			<?end for?>
		"""
	)
	handler.renders(person_app_id(), template=vt.identifier)


def test_output_all_controls(handler):
	"""
	Output all controls from all apps.

	This checks that we don't get any exceptions.
	"""

	vt = handler.make_viewtemplate(
		identifier="test_livingapi_output_all_controls",
		source="""
			<?for ds in datasources.values()?>
				<?if ds.app is not None and ds.app.controls is not None?>
					<?for c in ds.app.controls.values()?>
						<?print repr(c)?>
					<?end for?>
				<?end if?>
			<?end for?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_detail(handler, config_data):
	"""
	Test that detail templates work.
	"""

	vt = handler.make_viewtemplate(
		identifier="test_livingapi_detail",
		source="""
			<?print record.id?>
			<?print record.v_firstname?>
			<?print record.v_lastname?>
		"""
	)

	output = handler.renders(
		person_app_id(),
		config_data.persons.ae.id,
		template=vt.identifier,
	)
	expected = f"""
		{config_data.persons.ae.id}
		Albert
		Einstein
	"""
	assert lines(output) == lines(expected)


def test_sort_default_order_is_newest_first(handler, config_data):
	"""
	Check that the default sort order for records is descending by creation date.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includecontrols=0,
		),
		identifier="test_livingapi_sort_default_order_is_newest_first",
		source="""
			<?code lastcreatedat = None?>
			<?for p in datasources.persons.app.records.values()?>
				<?if lastcreatedat is not None and lastcreatedat > p.createdat?>
					Bad: <?print lastcreatedat?> > <?print p.createdat?>
				<?end if?>
			<?end for?>
		""",
	)

	assert not lines(handler.renders(person_app_id(), template=vt.identifier))


def test_record_extended_attributes(handler, config_data):
	"""
	Check that extended attributes (i.e. ``x_foo``) for ``Record`` objects work.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
		),
		identifier="test_livingapi_record_extended_attributes",
		source="""
			<?code r = first(app.records.values())?>
			<?code r.x_foo = 42?>
			<?print hasattr(r, "x_foo")?>
			<?print r.x_foo?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		42
	"""
	assert lines(output) == lines(expected)


def test_record_shortcuts(handler, config_data):
	"""
	Check that shortcut attributes for ``Record`` objects work.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
		),
		identifier="test_livingapi_record_shortcuts",
		source="""
			<?code papp = datasources.persons.app?>
			<?code ae = first(r for r in papp.records.values() if r.v_lastname == "Einstein")?>
			<?print repr(ae.fields.firstname.value)?>
			<?print repr(ae.f_firstname.value)?>
			<?print repr(ae.values.firstname)?>
			<?print repr(ae.v_firstname)?>
		""",
	)
	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		'Albert'
		'Albert'
		'Albert'
		'Albert'
	"""
	assert lines(output) == lines(expected)


def test_app_extended_attributes(handler, config_data):
	"""
	Check that extended attributes (i.e. ``x_foo``) for ``App`` objects work.
	"""


	vt = handler.make_viewtemplate(
		identifier="test_livingapi_app_extended_attributes",
		source="""
			<?code app.x_foo = 42?>
			<?print hasattr(app, "x_foo")?>
			<?print app.x_foo?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		42
	"""
	assert lines(output) == lines(expected)


def test_app_shortcuts(handler, config_data):
	"""
	Check that shortcut attributes for ``App`` objects work.
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL_LAYOUT,
			includeviews=True,
			includeparams=True,
		),
		identifier="test_livingapi_app_shortcuts",
		source="""
			app.controls.firstname.identifier = <?print repr(app.controls.firstname.identifier)?>
			app.c_firstname.identifier = <?print repr(app.c_firstname.identifier)?>
			app.params.test_bool_true.value = <?print repr(app.params.test_bool_true.value)?>
			app.p_test_bool_true.value = <?print repr(app.p_test_bool_true.value)?>
			app.pv_test_bool_true = <?print repr(app.pv_test_bool_true)?>
			<?code app.active_view = first(app.views)?>
			app.layout_controls.save.identifier = <?print repr(app.layout_controls.save.identifier)?>
			app.lc_save.identifier = <?print repr(app.lc_save.identifier)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		app.controls.firstname.identifier = 'firstname'
		app.c_firstname.identifier = 'firstname'
		app.params.test_bool_true.value = True
		app.p_test_bool_true.value = True
		app.pv_test_bool_true = True
		app.layout_controls.save.identifier = 'save'
		app.lc_save.identifier = 'save'
	"""
	assert lines(output) == lines(expected)


def test_insert_record(handler, config_data):
	"""
	Insert a record into the person app via the method ``App.insert()``.
	"""


	vt = handler.make_viewtemplate(
		identifier="test_livingapi_insert_record",
		source="""
			<?code r = app.insert(firstname="Isaac", lastname="Newton")?>
			<?print repr(r.v_firstname)?>
			<?print repr(r.v_lastname)?>
			<?print r.id?>
		"""
	)
	output1 = handler.renders(person_app_id(), template=vt.identifier)
	expected1 = """
		'Isaac'
		'Newton'
	"""

	output1 = lines(output1)
	id = output1[-1]
	assert output1[:-1] == lines(expected1)

	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
		),
		identifier="test_livingapi_insert_record_check_result",
		source=f"""
			<?code r = app.records['{id}']?>
			<?print repr(r.v_firstname)?>
			<?print repr(r.v_lastname)?>
		"""
	)
	output2 = handler.renders(person_app_id(), template=vt.identifier)
	expected2 = """
		'Isaac'
		'Newton'
	"""
	assert lines(output2) == lines(expected2)


def test_attributes_unsaved_record(handler):
	"""
	Check that various ``Record`` attributes will be set when a ``Record`` is saved.
	"""

	# Check that ``id``, ``createdat`` and ``createdby`` will be set when the
	# new record is saved
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_attributes_unsaved_record_create",
		source="""
			<?code r = app(firstname="Isaac", lastname="Newton")?>
			r.id=<?print r.id is not None?>
			r.createdat=<?print r.createdat is not None?>
			r.createdby=<?print r.createdby is not None?>
			r.save()=<?print r.save()?>
			r.id=<?print r.id is not None?>
			r.createdat=<?print r.createdat is not None?>
			r.createdby=<?print r.createdby.email?>
		"""
	)
	output1 = handler.renders(person_app_id(), template=vt.identifier)
	expected1 = f"""
		r.id=False
		r.createdat=False
		r.createdby=False
		r.save()=True
		r.id=True
		r.createdat=True
		r.createdby={user()}
	"""

	assert lines(output1) == lines(expected1)

	# Check that ``updatedat`` and ``updatedby`` will be set when the
	# record is saved (this even happens when the record hasn't been changed
	# however in this case no value fields will be changed)
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_attributes_unsaved_record_update",
		source="""
			<?code r = app(firstname="Isaac", lastname="Newton")?>
			r.id=<?print r.id is not None?>
			r.updatedat=<?print r.updatedat is not None?>
			r.updatedby=<?print r.updatedby is not None?>
			r.save()=<?print r.save()?>
			r.id=<?print r.id is not None?>
			r.updatedat=<?print r.updatedat is not None?>
			r.updatedby=<?print r.updatedby is not None?>
			r.save()=<?print r.save()?>
			r.id=<?print r.id is not None?>
			r.updatedat=<?print r.updatedat is not None?>
			r.updatedby=<?print r.updatedby.email?>
			r.v_date_of_birth=<?code r.v_date_of_birth = @(1642-12-25)?>
			r.save()=<?print r.save()?>
			r.id=<?print r.id is not None?>
			r.updatedat=<?print r.updatedat is not None?>
			r.updatedby=<?print r.updatedby.email?>
		"""
	)

	output2 = handler.renders(person_app_id(), template=vt.identifier)
	expected2 = f"""
		r.id=False
		r.updatedat=False
		r.updatedby=False
		r.save()=True
		r.id=True
		r.updatedat=False
		r.updatedby=False
		r.save()=True
		r.id=True
		r.updatedat=True
		r.updatedby={user()}
		r.v_date_of_birth=
		r.save()=True
		r.id=True
		r.updatedat=True
		r.updatedby={user()}
	"""

	assert lines(output2) == lines(expected2)


def test_app_views_on_demand(handler):
	"""
	Check that ``App.views`` will be loaded incrementally when it isn't activated
	in the ``DataSource``.

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_app_views_on_demand",
			source="""
				<?print isdict(app.views)?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = "True"
		assert lines(output) == lines(expected)


def test_app_parameters_on_demand(handler):
	"""
	Check that ``App.params`` will be loaded incrementally when it isn't activated
	in the ``DataSource``.

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_app_parameters_on_demand",
			source="""
				<?print app.params is not None?>
				<?print app.p_test_bool_true.value?>
				<?print app.pv_test_bool_true?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			True
			True
			True
		"""
		assert lines(output) == lines(expected)


def test_app_parameters_user_specific(handler):
	"""
	Check user specific versions of app parameters.

	A user specific version of an app parameter replaces the parameter for the
	current user (see :attr:`ll.la.App.params`). This also checks saving and
	deleting parameters of type ``string``.

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_app_parameters_user_specific",
			source="""
				<?code p = app.ownparams.get("test_user_specific", None)?>
				<?if p is None?>
					<?code p = app.add_param("test_user_specific", type="string", value="all")?>
				<?end if?>
				<?code p.user_override = True?>
				<?code p.save()?>
				<?code u = app.userparams.get("test_user_specific", None)?>
				<?if u is None?>
					<?code u = app.add_param("test_user_specific", type="string", value="user", user=globals.user)?>
				<?end if?>
				<?code u.save()?>
				<?print app.pv_test_user_specific?>
				<?print app.ownparams.test_user_specific.value?>
				<?print app.p_test_user_specific.user is globals.user?>
				<?code u.delete()?>
				<?print app.pv_test_user_specific?>
				<?code p.delete()?>
				<?print "test_user_specific" in app.params?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			user
			all
			True
			all
			False
		"""
		assert lines(output) == lines(expected)


def test_control_parameters(handler):
	"""
	Check parameters of controls.

	A parameter of a control replaces the parameter of the app for this
	control (see :attr:`ll.la.Control.params`). The parameters of a control
	are always loaded on demand.

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_control_parameters_create",
			source="""
				<?code c = app.c_firstname?>
				<?for p in [c.ownparams.get("test_control_param", None), app.ownparams.get("test_control_param", None)]?>
					<?if p is not None?>
						<?code p.delete()?>
					<?end if?>
				<?end for?>
				<?print "test_control_param" in c.params?>
				<?code a = app.add_param("test_control_param", type="string", value="app")?>
				<?code a.save()?>
				<?print c.pv_test_control_param?>
				<?print c.p_test_control_param.owner is app?>
				<?code p = c.add_param("test_control_param", type="string", description="desc", value="control")?>
				<?code p.save()?>
				<?print c.pv_test_control_param?>
				<?print p.owner is c?>
				<?print p.control is c?>
				<?print p.app is None?>
				<?print app.pv_test_control_param?>
				<?print app.c_lastname.pv_test_control_param?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			False
			app
			True
			control
			True
			True
			True
			app
			app
		"""
		assert lines(output) == lines(expected)

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_control_parameters_load",
			source="""
				<?code c = app.c_firstname?>
				<?code p = c.p_test_control_param?>
				<?print p.value?>
				<?print p.description?>
				<?print p.type?>
				<?print p.owner is c?>
				<?code c.pv_test_control_param = "changed"?>
				<?code p.save()?>
				<?print c.ownparams.test_control_param.value?>
				<?print app.pv_test_control_param?>
				<?code p.delete()?>
				<?print c.pv_test_control_param?>
				<?print "test_control_param" in c.ownparams?>
				<?code app.ownparams.test_control_param.delete()?>
				<?print "test_control_param" in c.params?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			control
			desc
			string
			True
			changed
			app
			app
			False
			False
		"""
		assert lines(output) == lines(expected)


def test_control_parameters_user_specific(handler):
	"""
	Check user specific versions of parameters of controls.

	For the rules see :attr:`ll.la.Control.params`.

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_control_parameters_user_specific",
			source="""
				<?code c = app.c_firstname?>
				<?for params in [c.userparams, c.ownparams]?>
					<?code p = params.get("test_control_user_specific", None)?>
					<?if p is not None?>
						<?code p.delete()?>
					<?end if?>
				<?end for?>
				<?code p = c.add_param("test_control_user_specific", type="string", value="all")?>
				<?code p.user_override = True?>
				<?code p.save()?>
				<?code u = c.add_param("test_control_user_specific", type="string", value="user", user=globals.user)?>
				<?code u.save()?>
				<?print c.pv_test_control_user_specific?>
				<?print c.ownparams.test_control_user_specific.value?>
				<?print c.userparams.test_control_user_specific.value?>
				<?print c.p_test_control_user_specific.user is globals.user?>
				<?print c.p_test_control_user_specific.control is c?>
				<?code u.delete()?>
				<?print c.pv_test_control_user_specific?>
				<?code p.delete()?>
				<?print "test_control_user_specific" in c.params?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			user
			all
			user
			True
			True
			all
			False
		"""
		assert lines(output) == lines(expected)


def test_user_attachments(handler):
	"""
	Check attachments of the current user.

	Attachments of a user can only be created, changed and deleted by this
	user (see :class:`ll.la.WithAttachments`).

	Note that this will not work via ``PythonHTTP``.
	"""

	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_user_attachments",
			source="""
				<?for a in list(globals.user.attachments.values())?>
					<?if a.label == "test_user_attachment"?>
						<?code a.delete()?>
					<?end if?>
				<?end for?>
				<?code a = globals.user.add_note_attachment("test_user_attachment", None, True, "first")?>
				<?code a.save()?>
				<?print a.id is not None?>
				<?print a.owner is globals.user?>
				<?print a.user is globals.user?>
				<?print a.app?>
				<?print a.id in globals.user.attachments?>
				<?code a.value = "second"?>
				<?code a.save()?>
				<?print a.value?>
				<?code a.delete()?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			True
			True
			True
			None
			True
			second
		"""
		assert lines(output) == lines(expected)


def test_appparams(handler, config_data):
	"""
	Check all app parameter types.

	We don'd load the app parameters on demand (this is done by another test).
	"""


	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeparams=True,
		),
		identifier="test_livingapi_appparam_bool",
		source="""
			test_bool_none.value=<?print repr(app.params.test_bool_none.value)?>
			test_bool_none.description=<?print app.params.test_bool_none.description?>
			test_bool_false.value=<?print repr(app.params.test_bool_false.value)?>
			test_bool_false.description=<?print app.params.test_bool_false.description?>
			test_bool_true.value=<?print repr(app.params.test_bool_true.value)?>
			test_bool_true.description=<?print app.params.test_bool_true.description?>

			test_int_none.value=<?print repr(app.params.test_int_none.value)?>
			test_int_none.description=<?print app.params.test_int_none.description?>
			test_int_value.value=<?print repr(app.params.test_int_value.value)?>
			test_int_value.description=<?print app.params.test_int_value.description?>

			test_number_none.value=<?print repr(app.params.test_number_none.value)?>
			test_number_none.description=<?print app.params.test_number_none.description?>
			test_number_value.value=<?print repr(app.params.test_number_value.value)?>
			test_number_value.description=<?print app.params.test_number_value.description?>

			test_str_none.value=<?print repr(app.params.test_str_none.value)?>
			test_str_none.description=<?print app.params.test_str_none.description?>
			test_str_value.value=<?print repr(app.params.test_str_value.value)?>
			test_str_value.description=<?print app.params.test_str_value.description?>

			test_color_none.value=<?print repr(app.params.test_color_none.value)?>
			test_color_none.description=<?print app.params.test_color_none.description?>
			test_color_value.value=<?print repr(app.params.test_color_value.value)?>
			test_color_value.description=<?print app.params.test_color_value.description?>

			test_datedelta_none.value=<?print repr(app.params.test_datedelta_none.value)?>
			test_datedelta_none.description=<?print app.params.test_datedelta_none.description?>
			test_datedelta_value.value=<?print repr(app.params.test_datedelta_value.value)?>
			test_datedelta_value.description=<?print app.params.test_datedelta_value.description?>

			test_datetimedelta_none.value=<?print repr(app.params.test_datetimedelta_none.value)?>
			test_datetimedelta_none.description=<?print app.params.test_datetimedelta_none.description?>
			test_datetimedelta_value.value=<?print repr(app.params.test_datetimedelta_value.value)?>
			test_datetimedelta_value.description=<?print app.params.test_datetimedelta_value.description?>

			test_monthdelta_none.value=<?print repr(app.params.test_monthdelta_none.value)?>
			test_monthdelta_none.description=<?print app.params.test_monthdelta_none.description?>
			test_monthdelta_value.value=<?print repr(app.params.test_monthdelta_value.value)?>
			test_monthdelta_value.description=<?print app.params.test_monthdelta_value.description?>

			test_upload_none.value=<?print repr(app.params.test_upload_none.value)?>
			test_upload_none.description=<?print app.params.test_upload_none.description?>
			test_upload_value.value=<?print repr(app.params.test_upload_value.value.mimetype)?>
			test_upload_value.description=<?print app.params.test_upload_value.description?>

			test_app_none.value=<?print repr(app.params.test_app_none.value)?>
			test_app_none.description=<?print app.params.test_app_none.description?>
			test_app_value.value=<?print repr(app.params.test_app_value.value.id)?>
			test_app_value.description=<?print app.params.test_app_value.description?>

			test_str_value.identifier=<?print app.p_test_str_value.identifier?>
			test_str_value.description=<?print app.p_test_str_value.description?>
			test_str_value.createdat=<?print isdatetime(app.p_test_str_value.createdat)?>
			test_str_value.createdby=<?print isdefined(app.p_test_str_value.createdby)?>
			test_str_value.updatedat=<?print isdefined(app.p_test_str_value.updatedat)?>
			test_str_value.updatedby=<?print isdefined(app.p_test_str_value.updatedby)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		test_bool_none.value=None
		test_bool_none.description=Test parameter test_bool_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_bool_false.value=False
		test_bool_false.description=Test parameter test_bool_false for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_bool_true.value=True
		test_bool_true.description=Test parameter test_bool_true for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_int_none.value=None
		test_int_none.description=Test parameter test_int_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_int_value.value=1777
		test_int_value.description=Test parameter test_int_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_number_none.value=None
		test_number_none.description=Test parameter test_number_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_number_value.value=42.5
		test_number_value.description=Test parameter test_number_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_str_none.value=None
		test_str_none.description=Test parameter test_str_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_str_value.value='gurk'
		test_str_value.description=Test parameter test_str_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_color_none.value=None
		test_color_none.description=Test parameter test_color_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_color_value.value=#369c
		test_color_value.description=Test parameter test_color_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_datedelta_none.value=None
		test_datedelta_none.description=Test parameter test_datedelta_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_datedelta_value.value=timedelta(days=12)
		test_datedelta_value.description=Test parameter test_datedelta_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_datetimedelta_none.value=None
		test_datetimedelta_none.description=Test parameter test_datetimedelta_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_datetimedelta_value.value=timedelta(days=1, seconds=45296)
		test_datetimedelta_value.description=Test parameter test_datetimedelta_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_monthdelta_none.value=None
		test_monthdelta_none.description=Test parameter test_monthdelta_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_monthdelta_value.value=monthdelta(3)
		test_monthdelta_value.description=Test parameter test_monthdelta_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_upload_none.value=None
		test_upload_none.description=Test parameter test_upload_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_upload_value.value='image/jpeg'
		test_upload_value.description=Test parameter test_upload_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_app_none.value=None
		test_app_none.description=Test parameter test_app_none for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_app_value.value='{person_app_id()}'
		test_app_value.description=Test parameter test_app_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!

		test_str_value.identifier=test_str_value
		test_str_value.description=Test parameter test_str_value for the LivingAPI test suite (test_appparams, test_vsql_*). Do not delete!
		test_str_value.createdat=True
		test_str_value.createdby=True
		test_str_value.updatedat=True
		test_str_value.updatedby=True
	"""
	assert lines(output) == lines(expected)


def test_view_control_overwrite_string(handler, config_data):

	source_print = """
	lang=<?print repr(app.active_view.lang if app.active_view else None)?>
	label=<?print repr(app.c_firstname.label)?>
	placeholder=<?print repr(app.c_firstname.placeholder)?>
	required=<?print repr(app.c_firstname.required)?>
	minlength=<?print repr(app.c_firstname.minlength)?>
	maxlength=<?print repr(app.c_firstname.maxlength)?>
	labelpos=<?print repr(app.c_firstname.labelpos)?>
	"""

	def source_switch(lang):
		return f"<?code app.active_view = first(v for v in app.views.values() if v.lang == {lang!r})?>"

	vt_no_view = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.CONTROLS,
		),
		identifier="test_livingapi_view_control_overwrite_string_noview",
		source=f"""
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_no_view.identifier)
	expected = """
		lang=None
		label='Vorname'
		placeholder=None
		required=True
		minlength=None
		maxlength=4000
		labelpos='left'
	"""
	assert lines(output) == lines(expected)

	vt_view_en = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL,
			includerecords=la.DataSourceConfig.IncludeRecords.CONTROLS,
		),
		identifier="test_livingapi_view_control_overwrite_string_view_en",
		source=f"""
			{source_switch('en')}
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_view_en.identifier)
	expected = """
		lang='en'
		label='Firstname (en)'
		placeholder='Full first name (en)'
		required=True
		minlength=3
		maxlength=30
		labelpos='bottom'
	"""
	assert lines(output) == lines(expected)

	vt_view_de = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL,
			includerecords=la.DataSourceConfig.IncludeRecords.CONTROLS,
		),
		identifier="test_livingapi_view_control_overwrite_string_view_de",
		source=f"""
			{source_switch('de')}
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_view_de.identifier)
	expected = """
		lang='de'
		label='Vorname (de)'
		placeholder='Vollständiger Vorname (de)'
		required=True
		minlength=3
		maxlength=30
		labelpos='top'
	"""
	assert lines(output) == lines(expected)


def test_view_control_overwrite_lookup_noneoption(handler, config_data):

	source_print = """
	lang=<?print repr(app.active_view.lang if app.active_view else None)?>
	isstr(none_key)=<?print isstr(app.c_country_of_birth.none_key)?>
	none_label=<?print app.c_country_of_birth.none_label?>
	"""

	def source_switch(lang):
		return f"<?code app.active_view = first(v for v in app.views.values() if v.lang == {lang!r})?>"

	vt_no_view = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
		),
		identifier="test_livingapi_view_control_overwrite_lookup_noview",
		source=f"""
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_no_view.identifier)
	expected = """
		lang=None
		isstr(none_key)=False
		none_label=
	"""
	assert lines(output) == lines(expected)

	vt_view_en = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
		),
		identifier="test_livingapi_view_control_overwrite_lookup_view_en",
		source=f"""
			{source_switch('en')}
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_view_en.identifier)
	expected = """
		lang='en'
		isstr(none_key)=True
		none_label=Nothing found!
	"""
	assert lines(output) == lines(expected)

	vt_view_de = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
		),
		identifier="test_livingapi_view_control_overwrite_lookup_view_de",
		source=f"""
			{source_switch('de')}
			{source_print}
		""",
	)

	output = handler.renders(person_app_id(), template=vt_view_de.identifier)
	expected = """
		lang='de'
		isstr(none_key)=True
		none_label=Nichts gefunden!
	"""
	assert lines(output) == lines(expected)


def test_globals_extended_attributes(handler, config_data):

	vt = handler.make_viewtemplate(
		identifier="test_livingapi_globals_extended_attributes",
		source=f"""
			<?code globals.x_foo = 42?>
			<?print hasattr(globals, "x_foo")?>
			<?print globals.x_foo?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		42
	"""
	assert lines(output) == lines(expected)


def test_globals_shortcuts(handler, config_data):

	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			includeparams=True, # Do this so that ``PythonHTTP`` works too.
		),
		identifier="test_livingapi_globals_shortcuts",
		source="""
			<?print repr(globals.datasources.persons.app.controls.firstname.identifier)?>
			<?print repr(globals.d_persons.app.c_firstname.identifier)?>
			<?print repr(globals.app.params.test_bool_true.value)?>
			<?print repr(globals.p_test_bool_true.value)?>
			<?print repr(globals.pv_test_bool_true)?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		'firstname'
		'firstname'
		True
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_globals_template_shortcuts(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		handler.make_internaltemplate(identifier="test_livingapi_globals_template_shortcuts_internal", source="")

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_globals_template_shortcuts",
			source="""
				<?print globals.t_test_livingapi_globals_template_shortcuts_internal.name?>
				<?print app.t_test_livingapi_globals_template_shortcuts_internal.name?>
				<?print globals.t_test_livingapi_globals_template_shortcuts_internal.fullname?>
				<?print app.t_test_livingapi_globals_template_shortcuts_internal.fullname?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = f"""
			test_livingapi_globals_template_shortcuts_internal
			test_livingapi_globals_template_shortcuts_internal
			app_{person_app_id()}.internaltemplates.test_livingapi_globals_template_shortcuts_internal
			app_{person_app_id()}.internaltemplates.test_livingapi_globals_template_shortcuts_internal
		"""
		assert lines(output) == lines(expected)


def test_view_defaultedfields_default(handler, config_data):
	testoptions = dict(
		withview=dict(
			activateview="<?code app.active_view = first(v for v in app.views.values() if v.lang == 'en')?>",
			expected=f"""
				'Walter'
				'Dörwald'
				@({datetime.date.today()})
				germany
				[]
				[]
				[]
				[]
			"""
		),
		withoutview=dict(
			activateview='',
			expected="""
				None
				None
				None
				['"firstname" wird benötigt.']
				[]
				[]
				[]
			""",
		),
	)

	for name, param in testoptions.items():
		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includeviews=True
			),
			identifier=f"test_view_defaultedfields_default_{name}",
			source=f"""
				{param['activateview']}
				<?code r = app()?>
				<?print repr(r.v_firstname)?>
				<?print repr(r.v_lastname)?>
				<?print repr(r.v_date_of_birth)?>
				<?print r.v_country_of_birth.key?>
				<?print r.f_firstname.errors?>
				<?print r.f_lastname.errors?>
				<?print r.f_date_of_birth.errors?>
				<?print r.f_country_of_birth.errors?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = param['expected']
		assert lines(output) == lines(expected)


def test_numbercontrol_attributes(handler, config_data):
	vt = handler.make_viewtemplate(
		identifier=f"test_numbercontrol_attributes",
		source="""
			<?code c = app.c_number?>
			precision1=<?print repr(c.precision)?>
			minimum1=<?print repr(c.minimum)?>
			maximum1=<?print repr(c.maximum)?>
			<?code c.precision = 4?>
			<?code c.minimum = -100?>
			<?code c.maximum = 100?>
			precision2=<?print int(c.precision)?>
			minimum2=<?print int(c.minimum)?>
			maximum2=<?print int(c.maximum)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		precision1=2
		minimum1=None
		maximum1=None
		precision2=4
		minimum2=-100
		maximum2=100
	"""
	assert lines(output) == lines(expected)


def test_changeapi_dirty(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier=f"test_changeapi_dirty",
		source="""
			<?for r in app.records.values()?>
				<?print r.f_date_of_birth.is_dirty()?>
				<?print r.is_dirty()?>
				<?code r.v_date_of_birth = r.v_date_of_birth?>
				<?print r.f_date_of_birth.is_dirty()?>
				<?print r.is_dirty()?>
				<?code r.v_date_of_birth = (r.v_date_of_birth or today()) + timedelta(1)?>
				<?print r.f_date_of_birth.is_dirty()?>
				<?print r.is_dirty()?>
				<?code r.v_date_of_birth += timedelta(1)?>
				<?print r.f_date_of_birth.is_dirty()?>
				<?print r.is_dirty()?>
				<?break?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		False
		False
		False
		False
		True
		True
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_changeapi_has_errors(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier=f"test_changeapi_has_errors",
		source="""
			<?code app.active_view = first(v for v in app.views.values() if v.lang == 'en')?>
			<?code r = app(firstname='01')?>
			<?print r.f_firstname.has_errors()?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = "True"
	assert lines(output) == lines(expected)


def check_field(handler, config_data, identifier, field, value, expected, isre=False):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
		),
		la.DataSourceConfig(
			identifier="fields",
			app=config_data.apps.fields,
			includeviews=True,
		),
		identifier=identifier,
		source=f"""
			<?for lang in ["en", "fr", "it", "de"]?>
				<?code app.active_view = first(v for v in app.views.values() if v.lang == lang)?>
				<?if app.active_view is None?>
					<?code app.active_view = first(v for v in app.views.values() if v.lang == 'en')?>
				<?end if?>
				<?code globals.lang = lang?>
				<?code r = app()?>
				<?code r.v_{field} = {value}?>
				<?print lang?>.value=<?print repr(r.v_{field})?>
				<?for (i, e) in enumerate(r.f_{field}.errors)?>
					<?print lang?>.errors<?print i?>=<?print e?>
				<?end for?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	output = lines(output)
	expected = lines(expected)

	if isre:
		assert len(output) == len(expected)
		for (o, e) in zip(output, expected):
			assert re.match(e, o)
	else:
		assert output == expected


def test_changeapi_fieldvalue_bool_string_true(handler, config_data):
	type = "<java.lang.String>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "str"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_string_true",
		"nobel_prize",
		"'Gurk'",
		f"""
			en.value=True
			fr.value=True
			it.value=True
			de.value=True
		""",
	)


def test_changeapi_fieldvalue_bool_string_false(handler, config_data):
	type = "<java.lang.String>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "str"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_string_true",
		"nobel_prize",
		"'faLse'",
		f"""
			en.value=False
			fr.value=False
			it.value=False
			de.value=False
		""",
	)
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_string_true",
		"nobel_prize",
		"'nO'",
		f"""
			en.value=False
			fr.value=False
			it.value=False
			de.value=False
		""",
	)
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_string_true",
		"nobel_prize",
		"'0'",
		f"""
			en.value=False
			fr.value=False
			it.value=False
			de.value=False
		""",
	)
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_string_true",
		"nobel_prize",
		"'oFf'",
		f"""
			en.value=False
			fr.value=False
			it.value=False
			de.value=False
		""",
	)


def test_changeapi_fieldvalue_bool_none(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_none",
		"nobel_prize",
		"None",
		"""
			en.value=None
			fr.value=None
			it.value=None
			de.value=None
		""",
	)


def test_changeapi_fieldvalue_bool_true(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_true",
		"nobel_prize",
		"True",
		"""
			en.value=True
			fr.value=True
			it.value=True
			de.value=True
		""",
	)


def test_changeapi_fieldvalue_str_required(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_str_required",
		"firstname",
		"None",
		"""
			en.value=None
			en.errors0="Firstname (en)" is required.
			fr.value=None
			fr.errors0=«Firstname (en)» est obligatoire.
			it.value=None
			it.errors0=È necessario "Firstname (en)".
			de.value=None
			de.errors0="Vorname (de)" wird benötigt.
		""",
	)


def test_changeapi_fieldvalue_str_limited_tooshort(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_str_limited_tooshort",
		"firstname",
		"'?'",
		"""
			en.value='?'
			en.errors0="Firstname (en)" is too short. You must use at least 3 characters.
			fr.value='?'
			fr.errors0=«Firstname (en)» est trop court. Vous devez utiliser au moins 3 caractères.
			it.value='?'
			it.errors0="Firstname (en)" è troppo breve. È necessario utilizzare almeno 3 caratteri.
			de.value='?'
			de.errors0="Vorname (de)" ist zu kurz. Sie müssen mindestens 3 Zeichen verwenden.
		""",
	)


def test_changeapi_fieldvalue_str_limited_toolong(handler, config_data):
	result = "?" * 31
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_str_limited_toolong",
		"firstname",
		"'?' * 31",
		f"""
			en.value='{result}'
			en.errors0="Firstname (en)" is too long. You may use up to 30 characters.
			fr.value='{result}'
			fr.errors0=«Firstname (en)» est trop long. Vous pouvez utiliser un maximum de 30 caractères.
			it.value='{result}'
			it.errors0="Firstname (en)" è troppo lungo. È possibile utilizzare un massimo di 30 caratteri.
			de.value='{result}'
			de.errors0="Vorname (de)" ist zu lang. Sie dürfen höchstens 30 Zeichen verwenden.
		""",
	)


def test_changeapi_fieldvalue_str_ok(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_str_ok",
		"firstname",
		"'Gurk'",
		"""
			en.value='Gurk'
			fr.value='Gurk'
			it.value='Gurk'
			de.value='Gurk'
		""",
	)


def test_changeapi_fieldvalue_str_unlimited_toolong(handler, config_data):
	result = "?"*4001
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_str_unlimited_toolong",
		"lastname",
		"'?'*4001",
		f"""
			en.value='{result}'
			en.errors0="Lastname (en)" is too long. You may use up to 4000 characters.
			fr.value='{result}'
			fr.errors0=«Lastname (en)» est trop long. Vous pouvez utiliser un maximum de 4000 caractères.
			it.value='{result}'
			it.errors0="Lastname (en)" è troppo lungo. È possibile utilizzare un massimo di 4000 caratteri.
			de.value='{result}'
			de.errors0="Nachname (de)" ist zu lang. Sie dürfen höchstens 4000 Zeichen verwenden.
		""",
	)


def test_changeapi_fieldvalue_geo_color(handler, config_data):
	type = "<com.livinglogic.ul4.Color>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "ll.color.Color"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_geo_color",
		"grave",
		"#000",
		f"""
			en.value=None
			en.errors0="Grave (en)" doesn't support the type {type}.
			fr.value=None
			fr.errors0=«Grave (en)» ne prend pas en charge le type {type}.
			it.value=None
			it.errors0="Grave (en)" non supporta il tipo {type}.
			de.value=None
			de.errors0="Grab (de)" unterstützt den Typ {type} nicht.
		""",
	)


def test_changeapi_fieldvalue_geo_none(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_geo_none",
		"grave",
		"None",
		"""
			en.value=None
			fr.value=None
			it.value=None
			de.value=None
		""",
	)


def test_changeapi_fieldvalue_date_color(handler, config_data):
	type = "<com.livinglogic.ul4.Color>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "ll.color.Color"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_color",
		"date_of_birth",
		"#000",
		f"""
			en.value=None
			en.errors0="Date of birth (en)" doesn't support the type {type}.
			fr.value=None
			fr.errors0=«Date of birth (en)» ne prend pas en charge le type {type}.
			it.value=None
			it.errors0="Date of birth (en)" non supporta il tipo {type}.
			de.value=None
			de.errors0="Geburtstag (de)" unterstützt den Typ {type} nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_wrongformat(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_wrongformat",
		"date_of_birth",
		"'Gurk'",
		"""
			en.value='Gurk'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value='Gurk'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='Gurk'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='Gurk'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datestring(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datestring",
		"date_of_birth",
		"'2000-02-29'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datestring_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datestring_de",
		"date_of_birth",
		"'29.02.2000'",
		"""
			en.value='29.02.2000'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datestring_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datestring_en",
		"date_of_birth",
		"'02/29/2000'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_minutes(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_minutes",
		"date_of_birth",
		"'2000-02-29T12:34'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_de",
		"date_of_birth",
		"'29.02.2000 12:34'",
		"""
			en.value='29.02.2000 12:34'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_en",
		"date_of_birth",
		"'02/29/2000 12:34'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_seconds(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_seconds",
		"date_of_birth",
		"'2000-02-29T12:34:56'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_de",
		"date_of_birth",
		"'29.02.2000 12:34:56'",
		"""
			en.value='29.02.2000 12:34:56'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_en",
		"date_of_birth",
		"'02/29/2000 12:34:56'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34:56'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34:56'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34:56'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_milliseconds(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_milliseconds",
		"date_of_birth",
		"'2000-02-29T12:34:56.987654'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_de",
		"date_of_birth",
		"'29.02.2000 12:34:56.987654'",
		"""
			en.value='29.02.2000 12:34:56.987654'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_en",
		"date_of_birth",
		"'02/29/2000 12:34:56.987654'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34:56.987654'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34:56.987654'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34:56.987654'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_minutes_with_tz(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_minutes_with_tz",
		"date_of_birth",
		"'2000-02-29T12:34+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_with_tz_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_with_tz_de",
		"date_of_birth",
		"'29.02.2000 12:34+01:00'",
		"""
			en.value='29.02.2000 12:34+01:00'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_with_tz_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_minutes_with_tz_en",
		"date_of_birth",
		"'02/29/2000 12:34+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34+01:00'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34+01:00'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34+01:00'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_seconds_with_tz(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_seconds_with_tz",
		"date_of_birth",
		"'2000-02-29T12:34:56+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_with_tz_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_with_tz_de",
		"date_of_birth",
		"'29.02.2000 12:34:56+01:00'",
		"""
			en.value='29.02.2000 12:34:56+01:00'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_with_tz_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_seconds_with_tz_en",
		"date_of_birth",
		"'02/29/2000 12:34:56+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34:56+01:00'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34:56+01:00'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34:56+01:00'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_str_ok_datetimestring_milliseconds_with_tz(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_ok_datetimestring_milliseconds_with_tz",
		"date_of_birth",
		"'2000-02-29T12:34:56.987654+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_with_tz_de(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_with_tz_de",
		"date_of_birth",
		"'29.02.2000 12:34:56.987654+01:00'",
		"""
			en.value='29.02.2000 12:34:56.987654+01:00'
			en.errors0="Date of birth (en)" doesn't support this date format.
			fr.value=@(2000-02-29)
			it.value=@(2000-02-29)
			de.value=@(2000-02-29)
		""",
	)


def test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_with_tz_en(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_str_semiok_datetimestring_milliseconds_with_tz_en",
		"date_of_birth",
		"'02/29/2000 12:34:56.987654+01:00'",
		"""
			en.value=@(2000-02-29)
			fr.value='02/29/2000 12:34:56.987654+01:00'
			fr.errors0=«Date of birth (en)» doit comporter une date valide.
			it.value='02/29/2000 12:34:56.987654+01:00'
			it.errors0="Date of birth (en)" deve essere una data.
			de.value='02/29/2000 12:34:56.987654+01:00'
			de.errors0="Geburtstag (de)" unterstützt dieses Datumsformat nicht.
		""",
	)


def test_changeapi_fieldvalue_date_none(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_date_none",
		"date_of_birth",
		"None",
		"""
			en.value=None
			en.errors0="Date of birth (en)" is required.
			fr.value=None
			fr.errors0=«Date of birth (en)» est obligatoire.
			it.value=None
			it.errors0=È necessario "Date of birth (en)".
			de.value=None
			de.errors0="Geburtstag (de)" wird benötigt.
		""",
	)


def test_changeapi_fieldvalue_lookup_color(handler, config_data):
	type = "<com.livinglogic.ul4.Color>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "ll.color.Color"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_color",
		"sex",
		"#000",
		f"""
			en.value=None
			en.errors0="Sex (en)" doesn't support the type {type}.
			fr.value=None
			fr.errors0=«Sex (en)» ne prend pas en charge le type {type}.
			it.value=None
			it.errors0="Sex (en)" non supporta il tipo {type}.
			de.value=None
			de.errors0="Geschlecht (de)" unterstützt den Typ {type} nicht.
		""",
	)


def test_changeapi_fieldvalue_lookup_unknown(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_unknown",
		"sex",
		"'nix'",
		"""
			en.value=None
			en.errors0=The option 'nix' for "Sex (en)" is unknown.
			fr.value=None
			fr.errors0=L'option 'nix' pour «Sex (en)» est inconnue.
			it.value=None
			it.errors0=L'opzione 'nix' per "Sex (en)" è sconosciuta.
			de.value=None
			de.errors0=Die Option 'nix' für "Geschlecht (de)" ist unbekannt.
		"""
	)


def test_changeapi_fieldvalue_lookup_foreign(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_foreign",
		"sex",
		"app.c_country_of_birth.lookupdata.usa",
		"""
			en.value=None
			en.errors0=The option <.*.LookupItem id='.*.usa' key='usa' label='USA'.*> in "Sex \\(en\\)" doesn't belong to this lookup.
			fr.value=None
			fr.errors0=L'option <.*.LookupItem id='.*.usa' key='usa' label='USA'.*> dans «Sex \\(en\\)» n'appartient pas à cette sélection.
			it.value=None
			it.errors0=L'opzione <.*.LookupItem id='.*.usa' key='usa' label='USA'.*> in "Sex \\(en\\)" non appartiene a questa selezione.
			de.value=None
			de.errors0=Die Option <.*.LookupItem id='.*.usa' key='usa' label='USA'.*> in "Geschlecht \\(de\\)" gehört nicht zu dieser Auswahl.
		""",
		isre=True,
	)


def test_changeapi_fieldvalue_lookup_str(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_str",
		"sex",
		"'male'",
		"""
			en.value=.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			fr.value=.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			it.value=.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			de.value=.*.LookupItem id='.*.male' key='male' label='Männlich \\(de\\)'.*>
		""",
		isre=True,
	)


def test_changeapi_fieldvalue_lookup_lookupitem(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_lookupitem",
		"sex",
		"app.c_sex.lookupdata.male",
		"""
			en.value=<.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			fr.value=<.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			it.value=<.*.LookupItem id='.*.male' key='male' label='Male \\(en\\)'.*>
			de.value=<.*.LookupItem id='.*.male' key='male' label='Männlich \\(de\\)'.*>
		""",
		isre=True,
	)


def test_changeapi_fieldvalue_lookup_none(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_lookup_none",
		"sex",
		"None",
		"""
			en.value=None
			fr.value=None
			it.value=None
			de.value=None
		""",
	)


def test_changeapi_fieldvalue_multipleapplookup_color(handler, config_data):
	type = "<com.livinglogic.ul4.Color>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "ll.color.Color"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_color",
		"field_of_activity",
		"#000",
		f"""
			en.value=[]
			en.errors0="Field of activity (en)" doesn't support the type {type}.
			fr.value=[]
			fr.errors0=«Field of activity (en)» ne prend pas en charge le type {type}.
			it.value=[]
			it.errors0="Field of activity (en)" non supporta il tipo {type}.
			de.value=[]
			de.errors0="Tätigkeitsfeld (de)" unterstützt den Typ {type} nicht.
		"""
	)


def test_changeapi_fieldvalue_multipleapplookup_type_foreign_ok(handler, config_data):
	type_color = "<com.livinglogic.ul4.Color>" if isinstance(handler, (JavaDB, GatewayHTTP)) else "ll.color.Color"

	find_physics = "first(r2 for r2 in globals.d_fields.app.records.values() if r2.v_name == 'Physics')";

	record = "<.*.Record id='.*' v_name='Physics' v_parent=<.*.Record id='.*' v_name='Science' state=SAVED.*> state=SAVED.*>"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_type_foreign_ok",
		"field_of_activity",
		f"[#000, None, '', r.f_field_of_activity.control.none_key, r, {find_physics}]",
		f"""
			en.value=\\[{record}\\]
			en.errors0="Field of activity \\(en\\)" doesn't support the type {type_color}.
			en.errors1=The referenced record in "Field of activity \\(en\\)" is from the wrong app.
			fr.value=\\[{record}\\]
			fr.errors0=«Field of activity \\(en\\)» ne prend pas en charge le type {type_color}.
			fr.errors1=L'enregistrement référencé dans «Field of activity \\(en\\)» appartient à la mauvaise application.
			it.value=\\[{record}\\]
			it.errors0="Field of activity \\(en\\)" non supporta il tipo {type_color}.
			it.errors1=Il record di riferimento in "Field of activity \\(en\\)" appartiene all'app sbagliata.
			de.value=\\[{record}\\]
			de.errors0="Tätigkeitsfeld \\(de\\)" unterstützt den Typ {type_color} nicht.
			de.errors1=Der referenzierte Datensatz in "Tätigkeitsfeld \\(de\\)" gehört zur falscher App.
		""",
		isre=True
	)


def test_changeapi_fieldvalue_multipleapplookup_record_ok(handler, config_data):
	find_physics = "first(r2 for r2 in globals.d_fields.app.records.values() if r2.v_name == 'Physics')";

	record = "<.*.Record id='.*' v_name='Physics' v_parent=<.*.Record id='.*' v_name='Science' state=SAVED.*> state=SAVED.*>"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_record_ok",
		"field_of_activity",
		f"[{find_physics}]",
		f"""
			en.value=\\[{record}\\]
			fr.value=\\[{record}\\]
			it.value=\\[{record}\\]
			de.value=\\[{record}\\]
		""",
		isre=True,
	)


def test_changeapi_fieldvalue_multipleapplookup_emptylist_ok(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_emptylist_ok",
		"field_of_activity",
		"[None, '', r.f_field_of_activity.control.none_key]",
		"""
			en.value=[]
			fr.value=[]
			it.value=[]
			de.value=[]
		""",
	)


def test_changeapi_fieldvalue_multipleapplookup_none_ok(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_none_ok",
		"field_of_activity",
		"None",
		"""
			en.value=[]
			fr.value=[]
			it.value=[]
			de.value=[]
		""",
	)


def test_changeapi_fieldvalue_multipleapplookup_multiple_records(handler, config_data):
	find_physics = "first(r2 for r2 in globals.d_fields.app.records.values() if r2.v_name == 'Physics')";
	find_mathematics = "first(r2 for r2 in globals.d_fields.app.records.values() if r2.v_name == 'Mathematics')";

	record_physics = "<.*.Record id='.*' v_name='Physics' v_parent=<.*.Record id='.*' v_name='Science' state=SAVED.*> state=SAVED.*>"
	record_mathematics = "<.*.Record id='.*' v_name='Mathematics' v_parent=<.*.Record id='.*' v_name='Science' state=SAVED.*> state=SAVED.*>"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_multipleapplookup_multiple_records",
		"field_of_activity",
		f"[{find_physics}, {find_mathematics}]",
		f"""
			en.value=\\[{record_physics}, {record_mathematics}\\]
			fr.value=\\[{record_physics}, {record_mathematics}\\]
			it.value=\\[{record_physics}, {record_mathematics}\\]
			de.value=\\[{record_physics}, {record_mathematics}\\]
		""",
		isre=True,
	)


def test_changeapi_fieldvalue_email_format(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_email_format",
		"email2",
		f"'foo'",
		"""
			en.value='foo'
			en.errors0="Email (en)" must be a valid email address.
			fr.value='foo'
			fr.errors0=«Email (en)» doit comporter une adresse e-mail valide.
			it.value='foo'
			it.errors0="Email (en)" deve essere un indirizzo email valido.
			de.value='foo'
			de.errors0="E-Mail (de)" muss eine gültige E-Mail-Adresse sein.
		""",
	)


def test_changeapi_fieldvalue_email_ok(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_email_ok",
		"email2",
		f"'livingapps@example.org'",
		"""
			en.value='livingapps@example.org'
			fr.value='livingapps@example.org'
			it.value='livingapps@example.org'
			de.value='livingapps@example.org'
		""",
	)


def test_changeapi_fieldvalue_phone_format(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_phone_format",
		"phone",
		f"'foo'",
		"""
			en.value='foo'
			en.errors0="Phone (en)" must be a valid phone number.
			fr.value='foo'
			fr.errors0=«Phone (en)» doit comporter un numéro de téléphone valide.
			it.value='foo'
			it.errors0="Phone (en)" deve essere un numero di telefono valido.
			de.value='foo'
			de.errors0="Telefon (de)" muss eine gültige Telefonnummer sein.
		""",
	)


def test_changeapi_fieldvalue_phone_ok(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_phone_ok",
		"phone",
		f"'+49 (0) 9876/54321'",
		"""
			en.value='+49 (0) 9876/54321'
			fr.value='+49 (0) 9876/54321'
			it.value='+49 (0) 9876/54321'
			de.value='+49 (0) 9876/54321'
		""",
	)


def test_changeapi_fieldvalue_url_format(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_url_format",
		"url",
		f"'foo://bar'",
		"""
			en.value='foo://bar'
			en.errors0="URL (en)" must be a valid URL in the form "http://www.xyz.com".
			fr.value='foo://bar'
			fr.errors0=«URL (en)» doit être au format «http://www.xyz.com».
			it.value='foo://bar'
			it.errors0="URL (en)" deve essere formato "http://www.xyz.com".
			de.value='foo://bar'
			de.errors0="URL (de)" muss eine gültige URL im Format "http://www.xyz.de" sein.
		""",
	)


def test_changeapi_fieldvalue_url_ok(handler, config_data):
	url = "https://www.example.org:80/foo/bar/baz.html?x=y&z=w#frag"

	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_url_ok",
		"url",
		f"'{url}'",
		f"""
			en.value='{url}'
			fr.value='{url}'
			it.value='{url}'
			de.value='{url}'
		""",
	)


def test_changeapi_fieldvalue_bool_required_none(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_required_none",
		"consent",
		"None",
		"""
			en.value=None
			en.errors0="Consent (en)" is required.
			fr.value=None
			fr.errors0=«Consent (en)» est obligatoire.
			it.value=None
			it.errors0=È necessario "Consent (en)".
			de.value=None
			de.errors0="Zustimmung (de)" wird benötigt.
		""",
	)


def test_changeapi_fieldvalue_bool_required_false(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_required_false",
		"consent",
		"False",
		"""
			en.value=False
			en.errors0="Consent (en)" only accepts "Yes".
			fr.value=False
			fr.errors0=«Consent (en)» n'accepte que «oui».
			it.value=False
			it.errors0="Consent (en)" accetta solo "sì".
			de.value=False
			de.errors0="Zustimmung (de)" akzeptiert nur "Ja".
		""",
	)


def test_changeapi_fieldvalue_bool_required_true(handler, config_data):
	check_field(
		handler,
		config_data,
		"test_changeapi_fieldvalue_bool_required_true",
		"consent",
		"True",
		"""
			en.value=True
			fr.value=True
			it.value=True
			de.value=True
		""",
	)


def test_view_attributes(handler, config_data):
	"""
	Check the ``View`` attributes ``login_required``, ``result_page`` and ``use_geo``
	(which are new in version 124).
	"""
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier=f"test_view_attributes",
		source="""
			<?code app.active_view = first(v for v in app.views.values() if v.lang == 'en')?>
			login_required=<?print app.active_view.login_required?>
			result_page=<?print app.active_view.result_page?>
			use_geo=<?print app.active_view.use_geo?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		login_required=False
		result_page=True
		use_geo=no
	"""
	assert lines(output) == lines(expected)


def test_view_specific_lookups(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier=f"test_view_specific_lookups",
		source="""
			<?code m = app.c_sex.lookupdata.male?><?code f = app.c_sex.lookupdata.female?>
			<?code app.active_view = first(v for v in app.views.values() if v.lang == 'en')?>
			lang.en=<?print app.active_view.lang?>
			m.en=<?print m.label?>
			f.en=<?print f.label?>
			<?code app.active_view = first(v for v in app.views.values() if v.lang == 'de')?>
			lang.de=<?print app.active_view.lang?>
			m.de=<?print m.label?>
			f.de=<?print f.label?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		lang.en=en
		m.en=Male (en)
		f.en=Female (en)
		lang.de=de
		m.de=Männlich (de)
		f.de=Weiblich (de)
	"""
	assert lines(output) == lines(expected)


def test_app_with_wrong_fields(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier=f"test_app_with_wrong_fields",
		source="""
			<?code r = app(gurk='hurz')?>
		"""
	)

	# TODO: common exception handling mechanism
	#output = handler.renders(person_app_id(), template=vt.identifier)


def test_record_save_with_sync(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includeviews=True
			),
			identifier=f"test_record_save_with_sync",
			source="""
				<?code r = app(notes='notes')?>
				<?code r.save(True, True)?>
				<?print r.id is not None?>
				<?print r.createdat is not None?>
				<?print r.createdby is not None?>
				<?print r.v_notes?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			True
			True
			True
			notes
		"""
		assert lines(output) == lines(expected)


def test_globals_seq(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_globals_seq",
			source="""
				<?print globals.seq()?>
				<?print globals.seq()?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		output = lines(output)
		assert output[0].isdigit()
		assert output[1].isdigit()
		assert int(output[0]) < int(output[1])


def test_app_seq(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="test_livingapi_app_seq",
			source="""
				<?print app.seq()?>
				<?print app.seq()?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		output = lines(output)
		assert output[0].isdigit()
		assert output[1].isdigit()
		assert int(output[0]) < int(output[1])


def test_record_add_error(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_record_add_error",
		source="""
			<?code r = app()?>
			<?print r.has_errors()?>
			<?code r.add_error('my error text')?>
			<?print r.has_errors()?>
			<?print r.errors?>
			<?code r.clear_errors()?>
			<?print r.has_errors()?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	# The first and last `True` stem from the fact that we have required fields
	expected = """
		True
		True
		['my error text']
		True
	"""
	assert lines(output) == lines(expected)


def test_field_add_error(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_field_add_error",
		source="""
			<?code r = app()?>
			<?print r.f_firstname.has_errors()?>
			<?code r.f_firstname.add_error('my error text')?>
			<?print r.f_firstname.has_errors()?>
			<?print r.has_errors()?>
			<?print r.f_firstname.errors?>
			<?code r.f_firstname.clear_errors()?>
			<?print r.f_firstname.has_errors()?>
			<?print r.has_errors()?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		False
		True
		True
		['my error text']
		False
		False
	"""
	assert lines(output) == lines(expected)


def test_flash_info(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_flash_info",
		source="""
			<?code globals.flash_info('Title', 'Message')?>
			<?for f in globals.flashes()?>
				<?print f.type?>
				<?print f.title?>
				<?print f.message?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		info
		Title
		Message
	"""
	assert lines(output) == lines(expected)


def test_flash_notice(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_flash_notice",
		source="""
			<?code globals.flash_notice('Title', 'Message')?>
			<?for f in globals.flashes()?>
				<?print f.type?>
				<?print f.title?>
				<?print f.message?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		notice
		Title
		Message
	"""
	assert lines(output) == lines(expected)


def test_flash_warning(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_flash_warning",
		source="""
			<?code globals.flash_warning('Title', 'Message')?>
			<?for f in globals.flashes()?>
				<?print f.type?>
				<?print f.title?>
				<?print f.message?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		warning
		Title
		Message
	"""
	assert lines(output) == lines(expected)


def test_flash_error(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_flash_error",
		source="""
			<?code globals.flash_error('Title', 'Message')?>
			<?for f in globals.flashes()?>
				<?print f.type?>
				<?print f.title?>
				<?print f.message?>
			<?end for?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		error
		Title
		Message
	"""
	assert lines(output) == lines(expected)


def test_log_debug(handler):
	vt = handler.make_viewtemplate(
		identifier="test_log_debug",
		source="""
			<?code globals.log_debug('foo', 'bar', 42)?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_log_info(handler):
	vt = handler.make_viewtemplate(
		identifier="test_log_info",
		source="""
			<?code globals.log_info('foo', 'bar', 42)?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_log_notice(handler):
	vt = handler.make_viewtemplate(
		identifier="test_log_notice",
		source="""
			<?code globals.log_notice('foo', 'bar', 42)?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_log_warning(handler):
	vt = handler.make_viewtemplate(
		identifier="test_log_warning",
		source="""
			<?code globals.log_warning('foo', 'bar', 42)?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_log_error(handler):
	vt = handler.make_viewtemplate(
		identifier="test_log_error",
		source="""
			<?code globals.log_error('foo', 'bar', 42)?>
		"""
	)

	handler.renders(person_app_id(), template=vt.identifier)


def test_assign_to_children_shortcut_attribute(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_assign_to_children_shortcut_attribute",
		source="""
			<?code r = app()?>
			<?code r.c_foo = {'bar': 'baz'}?>
			<?print r.c_foo?>
			<?code r.children = {}?>
			<?print r.children?>
			<?code r.children.foo = {}?>
			<?print r.children.foo?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		{'bar': 'baz'}
		{}
		{}
	"""
	assert lines(output) == lines(expected)


def test_assign_to_children_shortcut_attribute_wrong_type(handler):
	if isinstance(handler, JavaDB):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_assign_to_children_shortcut_attribute_wrong_type",
			source = """
				<?code r = app()?>
				<?code r.c_foo = 42?>
				<?print r.c_foo?>
			"""
		)

		try:
			handler.renders(person_app_id(), template=vt.identifier)
		except RuntimeError: # which exception is ok?
			pass
		else:
			assert "expected exception not raised" == ''


def test_view_controls(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier="test_livingapi_view_controls",
		source=f"""
			<?code papp = globals.d_persons.app?>
			<?code pview = first(app.views.values())?>
			<?code any_controls = False?>
			<?for (c, vc) in zip(app.controls.values(), pview.controls.values())?>
				<?if c is not vc.control?>
					Bad control: <?print repr(c)?><?print repr(vc)?>"
				<?end if?>
				<?if c.identifier != vc.identifier?>
					Bad control identifier: <?print repr(c)?><?print repr(vc)?>
				<?end if?>
				<?if c.type != vc.type?>
					Bad control type: <?print repr(c)?><?print repr(vc)?>
				<?end if?>
				<?if c.subtype != vc.subtype?>
					Bad control subtype: <?print repr(c)?><?print repr(vc)?>
				<?end if?>
				<?code any_controls = True?>
			<?end for?>
			<?print any_controls?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = "True"
	assert lines(output) == lines(expected)


def test_view_layout_controls(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL_LAYOUT,
		),
		identifier="test_livingapi_view_layout_controls",
		source=f"""
			<?code papp = globals.d_persons.app?>
			<?code pview = first(app.views.values())?>
			<?print "save" in pview.layout_controls?>
			<?print isinstance(pview.layout_controls.save, la.ButtonLayoutControl)?>
			<?print isinstance(pview.lc_save, la.ButtonLayoutControl)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_geo_dist(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_geo_dist",
		source="""
			<?code geo1 = globals.geo(49.955267, 11.591212)?>
			<?code geo2 = globals.geo(48.84672, 2.34631)?>
			<?code geo3 = globals.geo("Pantheon, Paris")?>
			<?code dist = globals.dist(geo1, geo2)?>
			<?print 680 < dist and dist < 690?>
			<?code dist = globals.dist(geo1, geo3)?>
			<?print 680 < dist and dist < 690?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_module_la(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_module_la",
		source="""
			<?print repr(la)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected1 = """
		<module la>
	"""
	expected2 = """
		<module 'la'>
	"""
	assert lines(output) == lines(expected1) or lines(output) == lines(expected2)


def test_isinstance_la(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_isinstance_la",
		source="""
			<?print isinstance(globals, la.Globals)?>
			<?print isinstance(app, la.App)?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_file_signature(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_signature",
		source="""
			<?code r = app()?>
			<?code r.v_signature_en2 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII"?>
			mimetype=<?print r.v_signature_en2.mimetype?>
			size=<?print r.v_signature_en2.size?>
			width=<?print r.v_signature_en2.width?>
			height=<?print r.v_signature_en2.height?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		mimetype=image/png
		size=68
		width=1
		height=1
	"""
	assert lines(output) == lines(expected)


def test_app_datasource(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includeviews=True
		),
		identifier="test_livingapi_app_datasource",
		source="""
			<?print app.datasource.app is app?>
			<?print app.c_field_of_activity.lookup_app.datasource is None?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		True
		True
	"""
	assert lines(output) == lines(expected)


def test_has_custom_lookupdata(handler, config_data):
	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="fields",
			app=config_data.apps.fields,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
		),
		identifier="test_livingapi_has_custom_lookupdata",
		source="""
			<?code r = app()?>
			<?print r.f_field_of_activity.has_custom_lookupdata()?>
			<?code r.f_field_of_activity.lookupdata = r.f_field_of_activity.lookupdata?>
			<?print r.f_field_of_activity.has_custom_lookupdata()?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		False
		True
	"""
	assert lines(output) == lines(expected)


def test_parameter_array(handler):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_parameter_array",
		source="""
			<?print globals.request.params["gurk"]?>
		"""
	)

	output = handler.renders(person_app_id(), template=vt.identifier, gurk=["hurz"])
	expected = """
		['hurz']
	"""
	assert lines(output) == lines(expected)


def test_record_attachments_on_demand(handler, config_data):
	if isinstance(handler, (PythonDB, JavaDB, GatewayHTTP)):

		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			),
			identifier="test_livingapi_record_attachments_on_demand",
			source="""
				<?code r1 = app()?>
				<?print repr(r1.attachments)?>
				<?code r2 = first(app.records.values())?>
				<?print repr(r2.attachments)?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			None
			{}
		"""
		assert lines(output) == lines(expected)


def test_app_templates_on_demand(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		handler.make_internaltemplate(
			identifier="test_livingapi_app_template_on_demand_internal",
			source="<?print app.t_test_livingapi_app_template_on_demand_internal.name?>",
		)

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_app_templates_on_demand",
			source="""
				<?render app.templates.test_livingapi_app_template_on_demand_internal(app=app)?>
				<?render app.t_test_livingapi_app_template_on_demand_internal(app=app)?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			test_livingapi_app_template_on_demand_internal
			test_livingapi_app_template_on_demand_internal
		"""
		assert lines(output) == lines(expected)


def test_template_libraries(handler):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="template_libraries",
			source="""
				<?render globals.templates.la_static_ul4()?>
				<?render globals.t_la_static_ul4()?>
				<?render globals.app.templates.la_static_ul4()?>
				<?render globals.app.t_la_static_ul4()?>
				<?print globals.template_library_version?>
				<?print globals.app.template_library_version?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			<script src="/static/ul4/1.16.1/dist/umd/ul4.js"></script>
			<script src="/static/ul4/1.16.1/dist/umd/ul4.js"></script>
			<script src="/static/ul4/1.16.1/dist/umd/ul4.js"></script>
			<script src="/static/ul4/1.16.1/dist/umd/ul4.js"></script>
			0
			0
		"""
		assert lines(output) == lines(expected)


def test_library_parameters(handler):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="library_parameters",
			source="""
				<?print globals.params.la_css_active_color_light.value?>
				<?print globals.p_la_css_active_color_light.value?>
				<?print globals.pv_la_css_active_color_light?>
				<?print globals.app.params.la_css_active_color_light.value?>
				<?print globals.app.p_la_css_active_color_light.value?>
				<?print globals.app.pv_la_css_active_color_light?>
				<?print globals.template_library_version?>
				<?print globals.app.template_library_version?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			#008bd2
			#008bd2
			#008bd2
			#008bd2
			#008bd2
			#008bd2
			0
			0
		"""
		assert lines(output) == lines(expected)


def test_template_library_versions(handler):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			identifier="template_library_versions",
			source="""
				<?print 0 in globals.template_libraries?>
				<?print globals.template_libraries[0].version?>
				<?print globals.template_libraries[0].templates?>
			"""
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			True
			0
			None
		"""
		assert lines(output) == lines(expected)

	if isinstance(handler, PythonDB):
		with handler.dbhandler:
			vars = handler.dbhandler.viewtemplate_data(person_app_id(), template=vt.identifier)
			globals = vars["globals"]
			assert 0 in globals.template_libraries
			assert globals.template_libraries[0].version == 0
			assert globals.template_libraries[0].templates is None
			# The version of the globals can't be changed
			with pytest.raises(AttributeError):
				globals.template_library_version = 1
			# Assigning an unknown version to the app must fail
			with pytest.raises(ValueError):
				globals.app.template_library_version = -1


def test_globals_urls(handler, config_data):
	vt = handler.make_viewtemplate(
		identifier="test_livingapi_globals_urls",
		source=f"""
			<?print globals.qrcode_url('https://my.living-apps.de/', 200)?>
			<?print globals.my_apps_url()?>
			<?print globals.my_tasks_url()?>
			<?print globals.catalog_url()?>
			<?print globals.chats_url()?>
			<?print globals.profile_url()?>
			<?print globals.account_url()?>
			<?print globals.logout_url()?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		https://{hostname()}/qr/generate?data=https%3A%2F%2Fmy.living-apps.de%2F&size=200
		https://{hostname()}/apps.htm
		https://{hostname()}/xist4c/web/aufgaben_id_393_.htm
		https://{hostname()}/katalog/home.htm
		https://{hostname()}/chats.htm
		https://{hostname()}/profil/index.htm
		https://{hostname()}/account.htm
		https://{hostname()}/login.htm?logout=standardCug
	"""
	assert lines(output) == lines(expected)


def test_app_urls(handler, config_data):
	ae = config_data.persons.ae

	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			recordfilter=f"r.id == '{ae.id}'",
		),
		identifier="test_livingapi_app_urls",
		source=f"""
			<?code ae = first(app.records.values())?>
			<?print app.template_url('gurk')?>
			<?print app.template_url('gurk', ae)?>
			<?print app.template_url('gurk', foo='bar')?>
			<?print app.template_url('gurk', foo=['bar', 'baz'])?>
			<?print app.template_url('gurk', foo=['gürk', 42])?>
			<?print app.template_url('gurk', gurk='hurz', hinz='kunz')?>
			<?print app.new_embedded_url(foo=42)?>
			<?print app.new_standalone_url(foo=42)?>
			<?print app.home_url()?>
			<?print app.datamanagement_url()?>
			<?print app.import_url()?>
			<?print app.tasks_url()?>
			<?print app.datamanagement_config_url()?>
			<?print app.permissions_url()?>
			<?print app.datamanageview_url('gurk')?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}?template=gurk
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}/{ae.id}?template=gurk
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}?template=gurk&foo=bar
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}?template=gurk&foo=bar&foo=baz
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}?template=gurk&foo=g%C3%BCrk&foo=42
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}?template=gurk&gurk=hurz&hinz=kunz
		https://{hostname()}/dateneingabe/{config_data.apps.persons.id}/new?foo=42
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}/new?foo=42
		https://{hostname()}/apps/{config_data.apps.persons.id}.htm
		https://{hostname()}/_id_36_.htm?uuid={config_data.apps.persons.id}&dId={config_data.apps.persons.id}&resetInfo=true&templateIdentifier=created_{config_data.apps.persons.id}
		https://{hostname()}/import-export/{config_data.apps.persons.id}.htm
		https://{hostname()}/_id_1073_.htm?uuid={config_data.apps.persons.id}&dId={config_data.apps.persons.id}&p_tpl_uuid={config_data.apps.persons.id}&resetInfo=true&templateIdentifier=created_task_{config_data.apps.persons.id}
		https://{hostname()}/datenmanagement-konfigurieren/{config_data.apps.persons.id}.htm
		https://{hostname()}/_id_833_.htm?uuid={config_data.apps.persons.id}&dId={config_data.apps.persons.id}&resetInfo=true
		https://{hostname()}/_id_36_.htm?uuid={config_data.apps.persons.id}&dId={config_data.apps.persons.id}&resetInfo=true&templateIdentifier=created_{config_data.apps.persons.id}_datamanage_master_gurk
	"""
	assert lines(output) == lines(expected)


def test_record_urls(handler, config_data):
	ae = config_data.persons.ae

	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			recordfilter=f"r.id == '{ae.id}'",
		),
		identifier="test_livingapi_record_urls",
		source=f"""
			<?code ae = first(app.records.values())?>
			<?print ae.template_url('gurk')?>
			<?print ae.template_url('gurk', foo='bar')?>
			<?print ae.edit_embedded_url(foo='bar')?>
			<?print ae.edit_standalone_url(foo='bar')?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}/{ae.id}?template=gurk
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}/{ae.id}?template=gurk&foo=bar
		https://{hostname()}/dateneingabe/{config_data.apps.persons.id}/{ae.id}/edit?foo=bar
		https://{hostname()}/gateway/apps/{config_data.apps.persons.id}/{ae.id}/edit?foo=bar
	"""
	assert lines(output) == lines(expected)


def test_globals_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_globals_dir",
			source=f"""
				<?whitespace stript?>
				<?code globals.x_gurk = 42?>
				<?for attrname in sorted(dir(globals))?>
					<?if not attrname.startswith(["t_", "p_", "pv_"])?>
						<?print attrname?>=<?print isdefined(getattr(globals, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			version=True
			hostname=True
			platform=True
			mode=True
			app=True
			record=True
			datasources=True
			externaldatasources=True
			user=True
			lang=True
			templates=True
			params=True
			request=True
			response=True
			custom=True
			form=True
			geo=True
			groups=True
			dist=True
			seq=True
			flashes=True
			flash_info=True
			flash_notice=True
			flash_warning=True
			flash_error=True
			log_debug=True
			log_info=True
			log_notice=True
			log_warning=True
			log_error=True
			scaled_url=True
			qrcode_url=True
			my_apps_url=True
			my_tasks_url=True
			catalog_url=True
			chats_url=True
			profile_url=True
			account_url=True
			logout_url=True
			x_gurk=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_app_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_globals_dir",
			source=f"""
				<?whitespace strip?>
				<?code app.x_gurk = 42?>
				<?for attrname in sorted(dir(app))?>
					<?if not attrname.startswith(["t_", "c_", "lc_", "p_", "pv_"])?>
						<?print attrname?>=<?print isdefined(getattr(app, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			globals=True
			name=True
			description=True
			lang=True
			startlink=True
			image=True
			iconlarge=True
			iconsmall=True
			createdat=True
			createdby=True
			updatedat=True
			updatedby=True
			templates=True
			controls=True
			layout_controls=True
			child_controls=True
			records=True
			recordcount=True
			installation=True
			categories=True
			params=True
			views=True
			active_view=True
			datasource=True
			datamanagement_identifier=True
			custom=True
			favorite=True
			insert=True
			add_param=True
			new_embedded_url=True
			new_standalone_url=True
			new_url=True
			template_url=True
			home_url=True
			datamanagement_url=True
			import_url=True
			tasks_url=True
			datamanagement_config_url=True
			permissions_url=True
			datamanageview_url=True
			seq=True
			menus=True
			panels=True
			x_gurk=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_record_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			),
			identifier="test_livingapi_record_dir",
			source=f"""
				<?whitespace strip?>
				<?code record = first(app.records.values())?>
				<?code record.x_gurk = 42?>
				<?for attrname in sorted(dir(record))?>
					<?if not attrname.startswith(["t_", "f_", "v_", "c_"])?>
						<?print attrname?>=<?print isdefined(getattr(record, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			app=True
			createdat=True
			createdby=True
			updatedat=True
			updatedby=True
			updatecount=True
			fields=True
			values=True
			children=True
			attachments=True
			errors=True
			details=True
			state=True
			template_url=True
			display_embedded_url=True
			display_standalone_url=True
			display_url=True
			edit_embedded_url=True
			edit_standalone_url=True
			edit_url=True
			custom=True
			x_gurk=True
			has_errors=True
			has_errors_in_active_view=True
			add_error=True
			clear_errors=True
			clear_all_errors=True
			is_deleted=True
			is_dirty=True
			save=True
			update=True
			delete=True
			executeaction=True
			add_file_attachment=True
			add_note_attachment=True
			add_url_attachment=True
			add_json_attachment=True
			send_mail=True
			count_child_records=True
			fetch_child_recordpage=True
			fetch_child_records=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_view_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_view_dir",
			source=f"""
				<?whitespace strip?>
				<?code view = first(app.views.values())?>
				<?code view.x_gurk = 42?>
				<?for attrname in sorted(dir(view))?>
					<?if not attrname.startswith(["c_", "lc_"])?>
						<?print attrname?>=<?print isdefined(getattr(view, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			name=True
			combined_type=True
			app=True
			order=True
			width=True
			height=True
			start=True
			end=True
			lang=True
			login_required=True
			result_page=True
			use_geo=True
			controls=True
			layout_controls=True
			focus_control=True
			focus_first_control=True
			custom=True
			x_gurk=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_control_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_control_dir",
			source=f"""
				<?whitespace strip?>
				<?code control = app.c_firstname?>
				<?code control.x_gurk = 42?>
				<?for attrname in sorted(dir(control))?>
					<?if not attrname.startswith(["t_"])?>
						<?print attrname?>=<?print isdefined(getattr(control, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			identifier=True
			type=True
			subtype=True
			fulltype=True
			app=True
			label=True
			description=True
			translations=True
			priority=True
			order=True
			default=True
			ininsertprocedure=True
			inupdateprocedure=True
			top=True
			left=True
			width=True
			height=True
			liveupdate=True
			tabindex=True
			required=True
			base_mode=True
			mode=True
			labelpos=True
			labelwidth=True
			autoalign=True
			in_active_view=True
			is_focused=True
			in_expert_search=True
			in_fulltext_search=True
			in_list=True
			in_mobile_list=True
			in_structured_search=True
			in_sum=True
			in_text=True
			minlength=True
			maxlength=True
			placeholder=True
			custom=True
			x_gurk=True
			save=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_layoutcontrol_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			identifier="test_livingapi_layoutcontrol_dir",
			source=f"""
				<?whitespace strip?>
				<?code layoutcontrol = first(app.views.values()).lc_save?>
				<?code layoutcontrol.x_gurk = 42?>
				<?for attrname in sorted(dir(layoutcontrol))?>
					<?if not attrname.startswith(["t_"])?>
						<?print attrname?>=<?print isdefined(getattr(layoutcontrol, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			id=True
			label=True
			identifier=True
			type=True
			subtype=True
			fulltype=True
			view=True
			top=True
			left=True
			width=True
			height=True
			z_index=True
			visible=True
			custom=True
			x_gurk=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_field_dir(handler, config_data):
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			),
			identifier="test_livingapi_field_dir",
			source=f"""
				<?whitespace strip?>
				<?code field = first(app.records.values()).f_firstname?>
				<?code field.x_gurk = 42?>
				<?for attrname in sorted(dir(field))?>
					<?if not attrname.startswith(["t_"])?>
						app.f_firstname.<?print attrname?>=<?print isdefined(getattr(field, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
				<?code field = first(app.records.values()).f_field_of_activity?>
				<?code field.x_gurk = 42?>
				<?for attrname in sorted(dir(field))?>
					<?if not attrname.startswith(["t_"])?>
						app.f_field_of_activity.<?print attrname?>=<?print isdefined(getattr(field, attrname))?>
						<?print "\\n"?>
					<?end if?>
				<?end for?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			app.f_firstname.control=True
			app.f_firstname.record=True
			app.f_firstname.label=True
			app.f_firstname.value=True
			app.f_firstname.is_empty=True
			app.f_firstname.is_dirty=True
			app.f_firstname.errors=True
			app.f_firstname.enabled=True
			app.f_firstname.writable=True
			app.f_firstname.visible=True
			app.f_firstname.has_errors=True
			app.f_firstname.add_error=True
			app.f_firstname.required=True
			app.f_firstname.set_error=True
			app.f_firstname.clear_errors=True
			app.f_firstname.custom=True
			app.f_firstname.x_gurk=True
			app.f_field_of_activity.control=True
			app.f_field_of_activity.record=True
			app.f_field_of_activity.label=True
			app.f_field_of_activity.value=True
			app.f_field_of_activity.is_empty=True
			app.f_field_of_activity.is_dirty=True
			app.f_field_of_activity.errors=True
			app.f_field_of_activity.enabled=True
			app.f_field_of_activity.writable=True
			app.f_field_of_activity.visible=True
			app.f_field_of_activity.has_errors=True
			app.f_field_of_activity.add_error=True
			app.f_field_of_activity.required=True
			app.f_field_of_activity.set_error=True
			app.f_field_of_activity.clear_errors=True
			app.f_field_of_activity.lookupdata=True
			app.f_field_of_activity.has_custom_lookupdata=True
			app.f_field_of_activity.custom=True
			app.f_field_of_activity.x_gurk=True
		"""
		assert sorted(lines(output)) == sorted(lines(expected))


def test_focus_control(handler, config_data):

	vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includeviews=True,
			),
		identifier="test_livingapi_focus_control",
		source=f"""
			<?code v = first(app.views.values())?>
			<?code app.active_view = v?>
			<?print v.focus_control.identifier or "None"?>
			<?print app.c_firstname.is_focused()?>
			<?print app.c_lastname.is_focused()?>
			<?code v.focus_control = app.c_firstname?>
			<?print v.focus_control.identifier or "None"?>
			<?print app.c_firstname.is_focused()?>
			<?print app.c_lastname.is_focused()?>
			<?code v.focus_control = app.c_lastname?>
			<?print v.focus_control.identifier or "None"?>
			<?print app.c_firstname.is_focused()?>
			<?print app.c_lastname.is_focused()?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		None
		False
		False
		firstname
		True
		False
		lastname
		False
		True
	"""
	assert lines(output) == lines(expected)


def test_focus_first_control(handler, config_data):

	vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
				includeviews=True,
			),
		identifier="test_livingapi_focus_control",
		source=f"""
			<?code v = first(app.views.values())?>
			<?code app.active_view = v?>
			<?print v.focus_control.identifier or "None"?>
			<?print app.c_firstname.is_focused()?>
			<?print app.c_lastname.is_focused()?>
			<?code v.focus_first_control()?>
			<?print v.focus_control.identifier or "None"?>
			<?print app.c_firstname.is_focused()?>
			<?print app.c_lastname.is_focused()?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = """
		None
		False
		False
		firstname
		True
		False
	"""
	assert lines(output) == lines(expected)


def test_globals_pv_attributes_settable(handler, config_data):
	# Setting attributes in this way only works if we have the attribute
	# (or can get them to be loaded incrementally)
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
			),
			identifier="test_livingapi_pv_attributes_settable",
			source=f"""
				<?code globals.pv_test_int_value = 17?>
				<?print globals.pv_test_int_value?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			17
		"""
		assert lines(output) == lines(expected)


def test_app_pv_attributes_settable(handler, config_data):
	# Setting attributes in this way only works if we have the attribute
	# (or can get them to be loaded incrementally)
	if not isinstance(handler, PythonHTTP):

		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
			),
			identifier="test_livingapi_pv_attributes_settable",
			source=f"""
				<?code app.pv_test_int_value = 17?>
				<?print app.pv_test_int_value?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			17
		"""
		assert lines(output) == lines(expected)


def test_custom_attributes(handler, config_data):
	ae = config_data.persons.ae

	vt = handler.make_viewtemplate(
		la.DataSourceConfig(
			identifier="persons",
			app=config_data.apps.persons,
			includerecords=la.DataSourceConfig.IncludeRecords.RECORDS,
			includecontrols=la.DataSourceConfig.IncludeControls.ALL_LAYOUT,
			includeviews=True,
			recordfilter=f"r.id == '{ae.id}'",
		),
		identifier="test_livingapi_app_urls",
		source=f"""
			<?code record = first(app.records.values())?>
			<?code view = first(app.views.values())?>

			<?code globals.custom = 42?>
			globals.custom=<?print globals.custom?>
			<?code globals.x_foo = 42?>
			globals.x_foo=<?print globals.x_foo?>

			<?code app.custom = 42?>
			app.custom=<?print app.custom?>
			<?code app.x_foo = 42?>
			app.x_foo=<?print app.x_foo?>

			<?code record.custom = 42?>
			record.custom=<?print record.custom?>
			<?code record.x_foo = 42?>
			record.x_foo=<?print record.x_foo?>

			<?code app.c_firstname.custom = 42?>
			app.c_firstname.custom=<?print app.c_firstname.custom?>
			<?code app.c_firstname.x_foo = 42?>
			app.c_firstname.x_foo=<?print app.c_firstname.x_foo?>

			<?code record.f_firstname.custom = 42?>
			record.f_firstname.custom=<?print record.f_firstname.custom?>
			<?code record.f_firstname.x_foo = 42?>
			record.f_firstname.x_foo=<?print record.f_firstname.x_foo?>

			<?code view.custom = 42?>
			view.custom=<?print view.custom?>
			<?code view.x_foo = 42?>
			view.x_foo=<?print view.x_foo?>

			<?code view.lc_save.custom = 42?>
			view.lc_save.custom=<?print view.lc_save.custom?>
			<?code view.lc_save.x_foo = 42?>
			view.lc_save.x_foo=<?print view.x_foo?>
		""",
	)

	output = handler.renders(person_app_id(), template=vt.identifier)
	expected = f"""
		globals.custom=42
		globals.x_foo=42
		app.custom=42
		app.x_foo=42
		record.custom=42
		record.x_foo=42
		app.c_firstname.custom=42
		app.c_firstname.x_foo=42
		record.f_firstname.custom=42
		record.f_firstname.x_foo=42
		view.custom=42
		view.x_foo=42
		view.lc_save.custom=42
		view.lc_save.x_foo=42
	"""
	assert lines(output) == lines(expected)


def test_user_change(handler, config_data):
	if not isinstance(handler, PythonHTTP):
		vt = handler.make_viewtemplate(
			la.DataSourceConfig(
				identifier="persons",
				app=config_data.apps.persons,
			),
			identifier="test_user_change",
			source=f"""
				<?print repr(globals.user.change("est123!", None, "nix@livinglogic.de"))?>
				<?print repr(globals.user.change("Test123!", None, "nix@livinglogic.de"))?>
				<?print globals.user.email?>
				<?print repr(globals.user.change("Test123!", None, "xyz"))?>
				<?code globals.user.change("Test123!", None, "walter@livinglogic.de")?>
			""",
		)

		output = handler.renders(person_app_id(), template=vt.identifier)
		expected = """
			['Das alte Passwort ist falsch!']
			[]
			nix@livinglogic.de
			['\"email\" muss eine gültige E-Mail-Adresse sein.']
		"""
		assert lines(output) == lines(expected)
