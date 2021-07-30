odoo.define('sale_product_set_website_sale.sets', function (require) {
"use strict";

require('web.dom_ready');
var signature = require('portal.signature_form');
var core = require('web.core');
var ajax = require('web.ajax');
var Widget = require('web.Widget');
var website_sale_utils = require('website_sale.utils');
var weContext = require("web_editor.context");
var _t = core._t;

if(!$('.oe_website_sale').length) {
    return $.Deferred().reject("DOM doesn't contain '.oe_website_sale'");
}

var ProductSets = Widget.extend({
    events: {
        'click #my_sets': 'display_product_sets',
    },
    init: function(){
        var self = this;
        this.product_set_ids = [];
        this.current_open_id = false;
        this.current_open_product_ids = false;
        this.page = 0;
        this.search = false;
        this.form_data = [];
        // Loading base view
        var set_loading = $.ajax({
            type: 'GET',
            url: '/shop/sets',
            data: {'count': true},
            success: function(res) {
                console.log("INIT", res);
                self.product_set_ids = JSON.parse(res);
                self.update_prodset_view();
            },
        });
        // Sale order data
        self.update_order_id_selectors();
        self.update_order_selectors();
        self.update_patient_selectors();
        // Products and sets and paginator
        self.update_pset_selectors();
        self.update_product_selectors();
        self.update_orders_id_selectors();
        $('.oe_website_sale .o_add_prodset, .oe_website_sale .o_add_prodset_dyn').click(function (e){
            self.add_new_products($(this), e);
        });
        // Search section
        $('.oe_website_sale .o_prodset_search').on('submit', function (event) {
            var self = $(this);
            if (!event.isDefaultPrevented() && !self.is(".disabled")) {
                event.preventDefault();
                var search = $(event.target).find('input[name="search"]').val();
                self.search = search;
                // console.log("search", self.search);
                $.ajax({
                    type: 'GET',
                    url: '/shop/sets/get',
                    data: {search: search},
                    success: function (res) {
                        $('#panel-product-sets').html(res);
                        ProductSets.prototype.update_pset_selectors();
                        ProductSets.prototype.update_product_selectors();
                    }
                });
            }
        });
        $('.oe_website_sale .o_products_search').on('submit', function (event) {
            var self = $(this);
            if (!event.isDefaultPrevented() && !self.is(".disabled")) {
                event.preventDefault();
                var search = $(event.target).find('input[name="search"]').val();
                self.search = search;
                $.ajax({
                    type: 'GET',
                    url: '/shop/sets/product/get',
                    data: {search: search},
                    success: function (res) {
                        $('#panel-product-category').html(res);
                        ProductSets.prototype.update_product_selectors();
                    }
                });
            }
        });
        $('.oe_website_sale').on('change', "form.js_state_product_sets", function (event) {
            if (!event.isDefaultPrevented()) {
                event.preventDefault();
                var state = $(this).find("input[name='state']:checked").val();
                var current_id = $(this).attr('data');
                self.action_set_state(parseInt(current_id), state);
            }
        });
    },
    action_set_state: function(product_set_id, state){
        var self = this;
        ajax.jsonRpc('/shop/sets/state/' + product_set_id, 'call', {
            'state': state
            }).done(function (res) {
                self.update_prodset_view();
                console.log("Show", res);
            });
    },
    display_product_sets: function() {
        if (this.product_set_ids.length === 0) {
            this.update_prodset_view();
            this.redirect_no_sets();
        }
        else {
            window.location = '/shop/sets';
        }
    },
    update_order_values: function (resp) {
        var self = $(this);
        console.log("ORDER VALUES", resp);
        // update data in order
        if ( resp.cart_quantity !== 0 ) {
            $('.order-id-section a.js_order_sale_print_json').attr('href', '/shop/sets/my/orders/pdf/'+resp.sale_order_id).unbind('click');
            $('.order-id-section').on('click', 'a.js_order_sale_validate_json',function (e) {
                ProductSets.prototype.validate_card(e);
            });
        } else {
            $('.order-id-section a.js_order_sale_validate_json').bind('click', function (e) {
                e.preventDefault();
            });
            $('.order-id-section a.js_order_sale_print_json').bind('click', function(e){
                e.preventDefault();
            });
        }
        $('.order-id-section input.js_order').select2('val', resp.sale_order_id);
        this.sale_order_id = resp.sale_order_id;
        this.last_website_so_id = resp.last_website_so_id;
        // ProductSets.prototype.update_order_selectors(); // update order selectors
        // ProductSets.prototype.update_patient_selectors(); // update patient selectors
        // ProductSets.prototype.update_pset_selectors(); // update product set selectors if opened
        // ProductSets.prototype.update_product_selectors(); // update product selectors if opened
        // $('.order-id-section input.js_order').select2('data', resp.results);
    },
    update_order_header_view: function (resp) {
        var self = this;

        // get order data for header
        $.ajax({
            type: 'GET',
            url: '/shop/sets/my/order',
            data: {
                order_id: resp.sale_order_id,
                get_order: true,
                get_page: 'own_sale_order',
            },
            success: function (res) {
                if (res) {
                    $('#panel-order-data').html(res);
                    ProductSets.prototype.update_order_selectors();
                    // console.log('RETURN SALE ORDER /shop/sets/my/order', resp);
                }
            },
        });
        // get data for patient
        $.ajax({
            type: 'GET',
            url: '/shop/sets/my/order',
            data: {
                order_id: resp.sale_order_id,
                get_order: true,
                get_page: 'own_patient_data',
            },
            success: function (res) {
                if (res) {
                    $('#panel-patient-order-data').html(res);
                    ProductSets.prototype.update_patient_selectors();
                    // console.log('RETURN PATIENT /shop/sets/my/order', resp);
                }
            },
        });
        $.ajax({
            type: 'GET',
            url: '/shop/sets/my/order',
            data: {
                order_id: resp.sale_order_id,
                get_order: true,
                get_page: 'product_set_sign',
            },
            success: function (res) {
                if (res) {
                    $('#panel-order-signature').html(res);
                    $('.o_portal_signature_form').each(function () {
                        var $elem = $(this);
                        var form = new signature.SignatureForm(null, $elem.data());
                        form.appendTo($elem);
                    });
                    console.log('RETURN SIGN /shop/sets/my/order', resp);
                }
            }
        });
    },
    update_order_view: function (resp) {
        console.log("ORDER VIEWS", resp);
        var self = this;
        var need_to_update = false;
        // get order data for report
        $.ajax({
            type: 'GET',
            url: '/shop/sets/my/order',
            data: {
                order_id: resp.sale_order_id,
            },
            success: function (res) {
                if (res) {
                    $('#current-order').html(res);
                    // console.log("RES ORDER SIDE VIEWS", resp);
                }
            },
        });
        // get order data for lines
        $.ajax({
            type: 'GET',
            url: '/shop/sets/my/order',
            data: {
                order_id: resp.sale_order_id,
                get_order_lines: true,
                get_page: 'own_sale_order_line',
            },
            success: function (res) {
                if (res) {
                    $('#panel-product-order-lines').html(res);
                    ProductSets.prototype.update_pset_selectors();
                    ProductSets.prototype.update_product_selectors();
                    // console.log("RES ORDER LINE", resp);
                }
            },
        });
        // get data for pickings
        // $.get('/shop/sets/my/order', {
        //         order: resp.sale_order_id,
        //         get_order: true,
        //         get_page: 'own_order_page_shipping',
        //     }).then( function (res) {
        //         if (res) {
        //             $('#picking-id-section').html(res);
        //             console.log("RES PICKINGS", resp);
        //         }
        // });
    },
    update_prodset_view: function() {
        var self = this;
        // console.log("Updating product set id: ", this.product_set_ids);
        if (this.product_set_ids.length > 0) {
            $('#my_sets').show();
            $('.my_sets_quantity').text(this.product_set_ids.length);
            ajax.jsonRpc("/shop/sets/opened", 'call', {
                'opened': true,
                'kwargs': {
                   'context': _.extend({'display_product_set_product': true}, weContext.get())
                }}).then(function (res) {
                    if (res === false){
                        self.current_open_id = false;
                        self.current_open_product_ids = false;
                    } else {
                        self.current_open_id = res[0];
                        self.current_open_product_ids = res[1];
                    }
                    // console.log("Current=", self, res);
                    if (self.current_open_id !== false) {
                        $('#show_sets').addClass('oe_product_set_open');
                    } else {
                        $('#show_sets').removeClass('oe_product_set_open');
                    }
                });
            // console.log("Showing my sets - this.product_set_ids.lenght=", this.product_set_ids.length, this, self);
        } else {
            $('#my_sets').hide();
            // console.log("Hiding my sets - this.product_set_ids.lenght=", this.product_set_ids.lenght);
        }
    },
    update_order_id_selectors: function () {
        var self = $(this);
        var initSelection = false;
        // console.log('order-id-section', $('.order-id-section').length);
        if ($('.order-id-section').length) {
            $('.order-id-section').on('change', 'input.js_order', function (e) {
                console.log("ON CHANGE SALE ID", e, self, this);
                ProductSets.prototype.update_order_values({
                    sale_order_id: e.added['id'],
                    last_website_so_id: e.removed['id'],
                    results: e.added,
                });
                ProductSets.prototype.update_order_header_view({
                    sale_order_id: e.added['id'],
                });
                ProductSets.prototype.update_order_view({
                    sale_order_id: e.added['id'],
                });
                ProductSets.prototype.update_pset_selectors();
                ProductSets.prototype.update_product_selectors();
            });
            $('.order-id-section').on('click', 'a.js_order_sale_save_json', function (e) {
                ProductSets.prototype.add_to_card_new(e);
            });
            $('.order-id-section').on('click', 'a.js_order_sale_new_json', function (e) {
                ProductSets.prototype.new_card(e);
            });
            $('.order-id-section a.js_order_sale_validate_json').bind('click', function (e) {
                e.preventDefault();
            });
            $('.order-id-section a.js_order_sale_print_json').bind('click', function(e){
                e.preventDefault();
            });
            $('.order-id-section input.js_order').select2({
                width: '100%',
                dropdownCssClass: "bigdrop",
                readonly: true,
                query: function (query) {
                    // console.log("PARTNER GET", $(query.element).attr('data-template-id'), query.term);
                    ajax.jsonRpc('/shop/sets/get/order', 'call', {
                        orders: true,
                        search: query.term,
                    }).done(function (res) {
                        console.log("ORDER", res);
                        query.callback(res);
                    });
                },
                initSelection: function (e, c) {
                    initSelection = true;
                    ajax.jsonRpc('/shop/sets/get/order/' + $(e).val(), 'call', {
                        orders: false,
                    }).done(function (res) {
                        return c(res);
                    });
                }
            });
        }
    },
    update_order_selectors: function () {
        var self = $(this);
        // console.log("order-section", $('.order-section').length, $('.order-section'));
        if ($('.order-section').length) {
            $('.order-section input.js_partner').select2({
                width: '100%',
                dropdownCssClass: "bigdrop",
                query: function (query) {
                    var sale_order = $(query.element).parents().find("imput[name='sale_order_id']");
                    var field_name = $(query.element).attr('data-field-name');
                    // var parent_id = ;
                    var parent_ids = [];
                    parent_ids.push($(query.element).parents().closest('*:has(input[name="parent-partner"])').find('input[name="parent-partner"]').val());

                    if (field_name === 'partner_id' || field_name === 'partner_shipping_id'){
                        parent_ids = false;
                    }
                    if (field_name === 'partner_contact_id') {
                        parent_ids = [];
                        parent_ids.push($(query.element).parents().closest('*:has(input[data-field-name="partner_shipping_id"])').find('input[data-field-name="partner_shipping_id"]').val());
                        parent_ids.push($(query.element).parents().closest('*:has(input[data-field-name="partner_id"])').find('input[data-field-name="partner_id"]').val());
                    }
                    // console.log("PARTNER GET", $(query.element).attr('data-template-id'), query.term);
                    ajax.jsonRpc('/shop/sets/partner', 'call', {
                        order: sale_order.val(),
                        field: field_name,
                        search: query.term,
                        parent: parent_ids,
                    }).done(function (res) {
                        // console.log("SINGLE READ", res, field_name);
                        query.callback(res);
                    });
                },
                initSelection: function (e, c) {
                    // var sale_order = $(e).parents().find("imput[name='sale_order_id']");
                    ajax.jsonRpc('/shop/sets/partner', 'call', {
                        // order: sale_order.val(),
                        partner_id: +$(e).val(),
                        field: $(e).attr('data-field-name'),
                        no_order: false,
                    }).done(function (res) {
                        // console.log("SINGLE INIT", res);
                        return c(res);
                    });
                }
            });
            $('.order-section input.js_partner_field_multiple').select2({
                width: '100%',
                multiple: true,
                dropdownCssClass: "bigdrop",
                query: function (query) {
                    var sale_order = $(query.element).parents().find("imput[name='sale_order_id']");
                    var field_name = $(query.element).attr('data-field-name');
                    // var parent_id = false;
                    var parent_ids = false;
                    if (field_name === 'assistant_contact_ids') {
                        // parent_id = $(query.element).parents().closest('*:has(input[data-field-name="partner_shipping_id"])').find('input[data-field-name="partner_shipping_id"]').val()
                        parent_ids = [];
                        parent_ids.push($(query.element).parents().closest('*:has(input[data-field-name="partner_shipping_id"])').find('input[data-field-name="partner_shipping_id"]').val());
                    }
                    // console.log("PARTNER GET", $(query.element).attr('data-template-id'), query.term);
                    ajax.jsonRpc('/shop/sets/partner', 'call', {
                        order: sale_order.val(),
                        field: field_name,
                        search: query.term,
                        parent: parent_ids,
                    }).done(function (res) {
                        console.log("MULLTI READ", res, field_name);
                        query.callback(res);
                    });
                },
                initSelection: function (e, c) {
                    // var sale_order = $(e).parents().find("imput[name='sale_order_id']");
                    ajax.jsonRpc('/shop/sets/partner', 'call', {
                        // order: sale_order.val(),
                        partner_id: $(e).val(),
                        field: $(e).attr('data-field-name'),
                        no_order: false,
                    }).done(function (res) {
                        console.log("MULTI INIT", res);
                        return c(res);
                    });
                }
            });
            $('.order-section').on('change', 'input.js_partner', function (ev) {
                // var input = $(ev.target);
                var inputs = $(ev.target).parents().closest('*:has(input[name="child-partner"])').find('input[name="child-partner"]');
                var parent_ids = [];
                parent_ids.push($(ev.target).parents().closest('*:has(input[name="parent-partner"])').find('input[name="parent-partner"]').val());

                if ($(this).attr('data-field-name') === 'partner_id') {
                    inputs.each(function () {
                        if (['partner_contact_id', 'partner_invoice_id', 'partner_shipping_id'].indexOf($(this).attr('data-field-name')) !== -1){
                            var field_name = $(this).attr('data-field-name');
                            var self = $(this);
                            ajax.jsonRpc('/shop/sets/partner', 'call', {
                                field: field_name,
                                parent: parent_ids,
                            }).done(function (res) {
                                if (res.results.length > 0) {
                                    self.select2('val', res.results[0].id)
                                    // console.log("DATA", self, field_name, res.results, res.results.length, res.results[0].id);
                                } else {
                                    self.select2('val', parent_ids[0])
                                }

                            });
                        }
                    });
                }
                if ($(this).attr('data-field-name') === 'partner_shipping_id') {
                    parent_ids = [];
                    parent_ids.push($(this).val());
                    inputs.each(function () {
                        if (['partner_contact_id'].indexOf($(this).attr('data-field-name')) !== -1){
                            var field_name = $(this).attr('data-field-name');
                            var self = $(this);
                            ajax.jsonRpc('/shop/sets/partner', 'call', {
                                field: field_name,
                                parent: parent_ids,
                            }).done(function (res) {
                                if (res.results.length > 0) {
                                    self.select2('val', res.results[0].id)
                                    // console.log("DATA", self, field_name, res.results, res.results.length, res.results[0].id);
                                } else {
                                    self.select2('val', parent_ids[0])
                                }

                            });
                        }
                    });
                }
                if ($(this).attr('data-field-name') === 'partner_contact_id') {
                    // console.log("PARTNER CONTACT", $('.o_portal_signature_form'));
                    if ($('.o_portal_signature_form').length) {
                        var $input = $('.o_portal_signature_form').closest('*:has(input[name="partner_name"])').find('input[name="partner_name"]');
                        // console.log("PARTNER CONTACT", $input, $(this).select2('data'), $(this));
                        if ($input.length) {
                            $input.val($(this).select2('data').text);
                        }
                    }
                }
            });
            $('.order-section').on('change', 'input.js_partner_field_multiple', function (ev) {
                console.log("PARENT js_partner_field_multiple", ev);
            });
        }
    },
    update_orders_id_selectors: function () {
        var self = $(this);
        if ($('.js_sale').length) {
            $('.js_sale a.js_orders').click(function (e) {
                $.ajax({
                    type: 'GET',
                    url: '/shop/sets/my/order',
                    data: {
                        order_id: $(e).val(),
                    },
                    success: function (res) {
                        if (res) {
                            $('#current-order').html(res);
                        }
                    },
                });
            });
        }
    },
    update_patient_selectors: function () {
        var self = $(this);
        console.log("patient-section", $('.patient-section').length);
        if ($('.patient-section').length) {
            $('#patient_date_of_birthID').datepicker({ dateFormat: 'yy-mm-dd' });
            $('#patient_surgery_dateID').datepicker({ dateFormat: 'yy-mm-dd' });
            $('.patient-section input.js_partner').select2({
                width: '100%',
                dropdownCssClass: "bigdrop",
                query: function (query) {
                    var sale_order = $(query.element).parents().find("imput[name='sale_order_id']");
                    var field_name = $(query.element).attr('data-field-name');
                    // console.log("PARTNER GET", $(query.element).attr('data-template-id'), query.term, $(query));
                    ajax.jsonRpc('/shop/sets/partner', 'call', {
                        order: sale_order.val(),
                        field: field_name,
                        search: query.term,
                        parent: false,
                    }).done(function (res) {
                        console.log("SINGLE READ", res);
                        query.callback(res);
                    });
                },
                createSearchChoice: function (term, data) {
                    if ($(data).filter(function () {
                        return this.text.localeCompare(term) === 0;
                    }).length === 0) {
                        return {
                            id: 0,
                            text: term
                        };
                    }
                },
                initSelection: function (e, c) {
                    ajax.jsonRpc('/shop/sets/partner/'+$(e).val(), 'call', {
                        field: $(e).attr('data-field-name'),
                    }).done(function (res) {
                        console.log("SINGLE", res);
                        return c(res);
                    });
                }
            });
        }
    },
    update_pset_selectors: function () {
        var self = $(this);
        console.log("o_prodset_pagination", $('.o_prodset_pagination').length);
        if ($('.o_prodset_pagination').length) {
            $('.o_prodset_pagination a.o_pager_previous').on('click', function (e) {
                var url = $(e.target).attr('href');
                $.get(url).then( function (res) {
                    // console.log("RES SEARCH SETS", res);
                    $('#panel-product-sets').html(res);
                });
            })
            $('.o_prodset_pagination a.o_pager_next').on('click', function (e) {
                var url = $(e.target).attr('href');
                $.get(url).then( function (res) {
                    // console.log("RES SEARCH SETS", res);
                    $('#panel-product-sets').html(res);
                });
            })
            $('.o_prodset_pagination a.o_pager_value').on('click', function (e) {
                var url = $(e.target).attr('href');
                $.get(url).then( function (res) {
                    // console.log("RES SEARCH SETS", res);
                    $('#panel-product-sets').html(res);
                });
            })
        }
        if ($('.pset-section').length) {
            // Manipulate quantity
            $('.pset-section').on('click', 'a.js_add_pset_cart_json', function (ev) {
                ev.preventDefault();
                var $link = $(ev.currentTarget);
                var $input = $link.parent().find("input");
                var $products = $input.parents().find('#pset-accordion');
                // var pset_id = +$input.closest('*:has(input[name="product_set_id"])').find('input[name="product_set_id"]').val();
                var pset_id = $input.attr('pset-data-row-id');
                var min = parseFloat($input.data("min") || 0);
                var max = parseFloat($input.data("max") || Infinity);
                var quantity = ($link.has(".fa-minus").length ? -1 : 1) + parseInt($input.val(), 10) || 0;
                var new_qty = quantity > min ? (quantity < max ? quantity : max) : min;
                // console.log("PSET", pset_id, $input, $products, $products.closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]'));
                // $('input[name="'+$input.attr("name")+'"]').add($input).filter(function () {
                //     var $pset = $(this).closest('*:has(input[name="add_pset_qty"])');
                //     return !$pset.length || +$pset.find('input[name="product_set_id"]').val() === pset_id;
                // }).val(new_qty).change();
                $input.val(new_qty).change();
                $products.closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]').filter(function (index) {
                    console.log("QTY", index, this, $(this).attr('pset-data-row-id'), pset_id);
                    return $(this).attr('pset-data-row-id') === pset_id;
                }).each(function () {
                    var $input = $(this);
                    var product_qty = $input.closest('*:has(input[name="hold_quantity"])').find('input[name="hold_quantity"]').val();
                    // console.log("POPULATE", $input.closest('*:has(input[name="hold_quantity"])').find('input[name="hold_quantity"]'));
                    $input.val(new_qty*product_qty).change()
                });
                if (quantity === 0) {
                    ProductSets.prototype.del_from_cart_product_set(ev);
                }
                return false;
            });
            // Add to current sale order
            $('.pset-section').on('click', 'a.o_prodset_add', function (e){
                ProductSets.prototype.add_to_cart_product_set(e);
            });
            $('.pset-section').on('click', 'a.o_prodset_del', function (e){
                    ProductSets.prototype.del_from_cart_product_set(e);
            });
            // Manipulation of the sets
            $('.pset-section').on('click', 'a.o_prodset_rm',function (e){
                var current_open_id = self.current_open_id;
                // console.log("Button duplicate", current_open_id, self);
                if (current_open_id !== false) {
                    ajax.jsonRpc('/shop/sets/remove/' + current_open_id)
                        .done(function (res) {
                            res = JSON.parse(res);
                            console.log("Remove res=", res);
                            if (res !== false) {
                                self.update_prodset_view();
                                console.log("Remove", res);
                                window.location = '/shop/sets';
                            }
                    });
                }
                else {
                    alert("You can delete sets with status set to Draft only!");
                }
            });
            $('.pset-section').on('click', 'a.o_prodset_duplicate', function(e){
                var current_open_id = self.current_open_id;
                console.log("Button duplicate", current_open_id, self);
                if (current_open_id !== false) {
                    ajax.jsonRpc('/shop/sets/duplicate/' + current_open_id)
                        .done(function (res) {
                            res = JSON.parse(res);
                            console.log("Duplicate res=", res);
                            if (res !== false) {
                                self.update_prodset_view();
                                console.log("Duplicate", res);
                                location.reload(true);
                            }
                    });
                }
                else {
                    alert("You can duplicate sets with status set to Draft only!");
                }
            });
        }
    },
    update_product_selectors: function () {
        var self = $(this);
        console.log("product-section", $('.product-section').length);
        if ($('.product-section').length) {
            // Manipulate quantity
            $('.product-section').on('click', 'a.js_add_pset_cart_product_json', function (ev) {
                ev.preventDefault();
                var $link = $(ev.currentTarget);
                var $input = $link.parent().find("input");
                var pset_product_id = +$input.closest('*:has(input[name="product_id"])').find('input[name="product_id"]').val();
                var min = parseFloat($input.data("min") || 0);
                var max = parseFloat($input.data("max") || Infinity);
                var quantity = ($link.has(".fa-minus").length ? -1 : 1) + parseInt($input.val(), 10) || 0;
                var new_qty = quantity > min ? (quantity < max ? quantity : max) : min;
                // console.log("PSET-PRODUCT", $link, pset_product_id, $input, $('input[name="'+$input.attr("name")+'"]'));
                $('input[name="'+$input.attr("name")+'"]').add($input).filter(function () {
                    var pset_product = $(this).closest('*:has(input[name="product_id"])');
                    return !pset_product.length || +pset_product.find('input[name="product_id"]').val() === pset_product_id;
                }).val(new_qty).change();
                return false;
            });
            // Add to current sale order
            $('.product-section').on('click', 'a.o_product_add', function (e){
                ProductSets.prototype.add_to_cart(e);
            });
            $('.product-section').on('click', 'a.o_product_del', function (e){
                ProductSets.prototype.del_from_cart(e);
            });
            // Manipulate products in sets
            $('.product-section').on('click', 'a.o_product_set_rm',function (e){
                ProductSets.prototype.product_rm_from_set(e, false);
            });
            $('.product-section').on('click', 'a.o_product_set_add',function (e){
                $('.prodset-section a.o_product_set_add').addClass('disabled');
                this.product_add_or_mv(e).then(function(o) {
                    $('.product-section a.o_product_set_add').removeClass('disabled');
                });
            });
            // Manipulate choice for product
            $('.product-section input.js_set_product_template').select2({
                width: "100%",
                dropdownCssClass: "bigdrop",
                query: function (query) {
                    ajax.jsonRpc('/shop/sets/product', 'call', {
                        template: $(query.element).attr('data-template-id'),
                        search: query.term,
                    }).done(function (res) {
                        console.log("TEMPLATE RES", res);
                        query.callback(res);
                    });
                },
                initSelection: function (e, c) {
                    ajax.jsonRpc('/shop/sets/product/'+$(e).val(), 'call', {
                        template: $(e).attr('data-template-id'),
                    }).done(function (res) {
                        return c(res);
                    });
                }
            });
            $('.product-section').on('change', 'input.js_set_product_template', function (ev) {
                var $input = $(ev.target).parents().closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]');
                var $input_lot = $(ev.target).parents().closest('*:has(input[name="lot_current_id"])').find('input[name="lot_current_id"]');
                // console.log("SELECT", $input, $(ev).attr('val'), $(ev.target).attr('data-row-id'));
                $input.filter(function (){
                    return $(this).attr('data-row-id') === $(ev.target).attr('data-row-id');
                }).attr('data-product-id', $(ev).attr('val'))
                $input_lot.filter(function (){
                    return $(this).attr('data-row-id') === $(ev.target).attr('data-row-id');
                }).attr('data-lot-product-id', $(ev).attr('val'))
            });
            // Manipulate choice for product lot
            $('.product-section input.js_product_lot').select2({
                width: "50%",
                dropdownCssClass: "bigdrop",
                query: function (query) {
                    ajax.jsonRpc('/shop/sets/product/lot', 'call', {
                        product: $(query.element).attr('data-lot-product-id'),
                        search: query.term,
                    }).done(function (res) {
                        console.log("RES LOT", res);
                        query.callback(res);
                    });
                },
                initSelection: function (e, c) {
                    console.log("INIT LOT", e);
                    ajax.jsonRpc('/shop/sets/product/lot/'+$(e).val(), 'call', {
                        lot: $(e).val(),
                        product: $(e).attr('data-lot-product-id'),
                    }).done(function (res) {
                        console.log("LOT", res);
                        return c(res);
                    });
                }
            });
            $('.product-section').on('change', 'input.js_product_lot', function (ev) {
                var $input = $(ev.target).parents().closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]');
                // console.log("SELECT", $input, $(ev).attr('val'), $(ev.target).attr('data-row-id'));
                $input.filter(function (){
                    return $(this).attr('data-row-id') === $(ev.target).attr('data-row-id');
                }).attr('data-lot-id', $(ev).attr('val'))
            });
        }
    },
    // Manipulate sets
    product_add_to_set: function($el, e){
        var self = this;
        var product_id = parseInt($el.data('product-product-id'), 10);
        var prodset = tr.data('prodset-id');

        if (!product_id && e.currentTarget.classList.contains('o_add_prodset_dyn')) {
            product_id = parseInt($el.parent().find('.product_id').val());
        }
        if (product_id) {
            ajax.jsonRpc('/shop/sets/product/add/' + prodset + '/' + product).done(function (current_set_id) {
                if (self.current_set_id !== current_set_id){
                    self.current_set_id = current_set_id;
                }
                if (current_set_id && !_.contains(self.product_set_ids, current_set_id)) {
                    self.product_set_ids.push(current_set_id);
                }
                self.update_prodset_view();
                website_sale_utils.animate_clone($('#my_sets'), $el.closest('form'), 25, 40);
                $el.prop("disabled", true).addClass('disabled');
                console.log("Pushing product_id=", product_id, " into current_set_id=", current_set_id);
            });
        }
    },
    product_rm_from_set: function(e, deferred_redirect){
        var tr = $(e.currentTarget).parents('tr');
        var prodset = tr.data('prodset-id');
        var prodline = tr.data('prodline-id');
        var product = tr.data('product-id');
        var self = this;
        var current_set_id = self.current_open_id;
        console.log("Remove", e, deferred_redirect, prodset, prodline);
        ajax.jsonRpc('/shop/sets/product/remove/' + prodset + '/' + product).done(function (res) {
            $(tr).hide();
            current_set_id = res;
        });
        this.product_set_ids = _.without(this.product_set_ids, current_set_id);
        if (this.product_set_ids.length === 0) {
            deferred_redirect = deferred_redirect ? deferred_redirect : $.Deferred();
            deferred_redirect.then(function() {
                self.redirect_no_sets();
            });
        }
        this.update_prodset_view();
    },
    product_mv_from_set: function(e){
        // Under develop
    },
    product_add_or_mv: function(e){
        return $('#b2b_prodset').is(':checked') ? this.product_add_to_set(e) : this.product_mv_from_set(e);
    },
    product_set_edit: function(e){
        var self = this;
        var product_set = $(e.currentTarget).parent().attr('data');
        var $form = $(e.currentTarget).parent().parent().closest('form');

        e.preventDefault();
        console.log("Product_set=", product_set, $(e.currentTarget).parent(), $(e.currentTarget), $form, $(this));
        ajax.jsonRpc("/shop/sets/modal/" + product_set)
            .done(function (modal) {
            console.log("Return modal", modal);
            var $modal = $(modal);
            $form.addClass('css_options');
            $modal.appendTo($form)
                .modal()
                .on('hidden.bs.modal', function () {
                    $form.removeClass('css_options'); // possibly reactivate opacity (see above)
                    //$(e.currentTarget).remove();
                });

            $modal.on('click', '.a-submit', function (ev) {
                var $a = $(ev.currentTarget);
                var name = $form.find('input[name="name"]').val();
                var code = $form.find('input[name="code"]').val();
                ajax.jsonRpc('/shop/sets/update_desc/' + product_set, 'call', {
                    'name': name,
                    'code': code,
                    'lang': weContext.get().lang,
                    }).done( function (res) {
                        self.update_prodset_view();
                        //console.log("Show=", res, $a);
                        window.location = '/shop/sets';
                    });
                $modal.modal('hide');
                ev.preventDefault();
            });
        });
        return false;
    },
    get_all_field_data: function (e, names) {
        var self = this;
        var data_ids = [];
        var current = $(e.currentTarget).parents(); // get current section
        names.forEach(function (name, key) {
            var field_name = names[key];
            console.log("GET NAME %s", field_name);
            if (field_name === 'order-data') {
                data_ids.push({id: $('.order-id-section input.js_order').val()});
            }
            current.closest('*:has(input[name="'+field_name+'"]),*:has(textarea[name="'+field_name+'"])').find('input[name="'+field_name+'"],textarea[name="'+field_name+'"]').each(function () {
                var $input = $(this);
                var field_name = $(this).attr('data-field-name');
                var chain = {};
                // console.log("CLASS", $(this).attr('class'), $input.val(), $input.select2('data'));
                if ($(this).attr('class').search('js_partner_field_multiple') !== -1) {
                    chain[field_name] = [$input.val().split(','), $input.select2('data')];
                    // } else if ($(this).attr('class').search('js_patient_date') !== -1) {
                    //     chain[field_name] = $.datepicker.parseDate("yy-mm-dd", $input.val());
                } else if ($(this).attr('class').search('js_partner') !== -1) {
                    chain[field_name] = [$input.val(), $input.select2('data').text];
                } else {
                    chain[field_name] = $input.val();
                }
                data_ids.push(chain);
            })
        });
        console.log("DATA", data_ids);
        return data_ids;
    },
    // open blank sale order
    new_card: function (e) {
        var self = this;
        // var names = ['parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        // var order_data = this.get_all_field_data(e, names);
        self.blockUI_order()
        var add_to_cart = ajax.jsonRpc("/shop/sets/cart/new_card_json", 'call', {
            'product_set_id': false,
            'product_ids': false,
            'data_mode': 'new',
            'display': false,
            'partners': false,
        });
        add_to_cart.fail(function (resp) {
            $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_to_cart.then(function(resp) {
            $.unblockUI();
            if (resp.warning) {
                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
            if (resp.display === true) {
                $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
            }
            // console.log("NEW ORDER", resp);
            $('#panel-product-sets').empty(); // clear da
            ProductSets.prototype.update_order_header_view(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
            ProductSets.prototype.update_order_values(resp);
        });
        return add_to_cart;
    },
    // Save order only partners data
    add_to_card_new: function (e) {
        var self = this;
        var names = ['order-data', 'parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var order_data = this.get_all_field_data(e, names);
        self.blockUI_order()
        var add_to_cart = ajax.jsonRpc("/shop/sets/cart/update_json", 'call', {
            'product_set_id': false,
            'product_ids': false,
            'data_mode': 'edit',
            'display': false,
            'partners': order_data,
        });
        add_to_cart.fail(function (resp) {
            $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_to_cart.then(function(resp) {
            $.unblockUI();
            if (resp.warning) {

                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
            if (resp.display === true) {
                $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
            }
            $('#panel-product-sets').empty(); // clear my choice data
            ProductSets.prototype.update_order_header_view(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
            ProductSets.prototype.update_order_values(resp); // update sale order id
        });
        return add_to_cart;
    },
    // Validate sale order
    validate_card: function (e) {
        var self = this;
        var names = ['order-data', 'parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var order_data = this.get_all_field_data(e, names);
        self.blockUI_order()
        var add_to_cart = ajax.jsonRpc("/shop/sets/cart/validate_json", 'call', {
            'product_set_id': false,
            'product_ids': false,
            'data_mode': 'edit',
            'display': false,
            'partners': order_data,
        });
        add_to_cart.fail(function (resp) {
            $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_to_cart.then(function(resp) {
            $.unblockUI();
            if (resp.warning) {
                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
            if (resp.display === true) {
                $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
            }
            $('#panel-product-sets').empty(); // clear da
            console.log("VALIDATE ORDER", resp);
            ProductSets.prototype.update_order_header_view(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
            ProductSets.prototype.update_order_values(resp);
        });
        return add_to_cart;
    },
    // add/del directly product to sale order
    add_to_cart: function(e) {
        var self = this;
        var current = $(e.currentTarget).parent(); // get current section
        var data_mode = $(e.currentTarget).attr('data-mode');
        var product_ids = [];
        var names = ['order-data', 'parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var order_data = this.get_all_field_data(e, names);
        current.closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]').each(function () {
            var $input = $(this);
            var product_id = $input.attr('data-product-id');
            var lot_id = $input.attr('data-lot-id');
            var row_id = $input.attr('data-row-id');
            var chain = {};
            chain[product_id] = [lot_id, $input.val(), row_id];
            console.log("PRODUCT ALONE ID", product_id, chain);
            product_ids.push(chain);
        })
        self.blockUI_order();
        var add_to_cart = ajax.jsonRpc("/shop/sets/cart/update_json", 'call', {
            'product_set_id': false,
            'product_ids': product_ids,
            'data_mode': data_mode,
            'display': false,
            'partners': order_data,
        });
        add_to_cart.fail(function (resp) {
           $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_to_cart.then(function(resp) {
            $.unblockUI();
            if (resp.warning) {
                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
            if (resp.display === true) {
                $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
            }
            $('#panel-product-sets').empty(); // clear dat
            ProductSets.prototype.update_order_values(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
        });
        return add_to_cart;
    },
    del_from_cart: function(e) {
        var self = this;
        var current = $(e.currentTarget).parent(); // get current section
        var data_mode = $(e.currentTarget).attr('data-mode');
        var product_ids = [];
        var names = ['order-data', 'parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var order_data = this.get_all_field_data(e, names);
        current.closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]').each(function () {
            var $input = $(this);
            var product_id = $input.attr('data-product-id');
            var lot_id = $input.attr('data-lot-id');
            var row_id = $input.attr('data-row-id');
            var chain = {};
            chain[product_id] = [lot_id, $input.val(), row_id];
            console.log("DEL PRODUCT ALONE ID", product_id, chain);
            product_ids.push(chain);
        })
        self.blockUI_order();
        var add_to_cart = ajax.jsonRpc("/shop/sets/cart/update_json", 'call', {
            'product_set_id': false,
            'product_ids': product_ids,
            'data_mode': data_mode,
            'display': false,
            'partners': order_data,
        });
        add_to_cart.fail(function (resp) {
           $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_to_cart.then(function(resp) {
            $.unblockUI();
            if (resp.warning) {
                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
            if (resp.display === true) {
                $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
            }
            $('#panel-product-sets').empty(); // clear dat
            ProductSets.prototype.update_order_values(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
        });
        return add_to_cart;
    },
    // add/del set to sale order
    del_from_cart_product_set: function(e) {
        var current = $(e.currentTarget).parent(); // get current section
        var product_set = $(e.currentTarget).attr('value');
        var data_mode = $(e.currentTarget).attr('data-mode');
        var names = ['order-data', 'parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var product_ids = [];
        var order_data = this.get_all_field_data(e, names);
        return this.add_sets_to_cart(product_set, current.find('input[name="add_pset_qty"]').val() || 1, product_ids, data_mode, order_data);
    },
    add_to_cart_product_set: function(e){
        var current = $(e.currentTarget).parent(); // get current section
        var product_set = $(e.currentTarget).attr('value');
        var product_set_childs = $(e.currentTarget).attr('data-childs');
        var data_mode = $(e.currentTarget).attr('data-mode');
        var found_product_ids = current.parents().find(product_set_childs);
        var product_ids = [];
        var names = ['parent-partner', 'child-partner', 'assistant-partners', 'assistant-users', 'parent-data'];
        var order_data = this.get_all_field_data(e, names);

        found_product_ids.closest('*:has(input[name="add_qty"])').find('input[name="add_qty"]').each(function () {
            var $input = $(this);
            var product_id = $input.attr('data-product-id');
            var lot_id = $input.attr('data-lot-id');
            var chain = {};
            chain[product_id] = [lot_id, $input.val()];
            console.log("PRODUCT ID", product_set, product_id, chain);
            product_ids.push(chain);
        })
        console.log("ARRAY", product_ids);
        // console.log("Add", current, product_set, current.find('input[name="add_qty"]'));
        // can be hidden if empty
        // $('#my_cart').removeClass('hidden');
        // website_sale_utils.animate_clone($('#my_cart'), btn, 25, 40);
        return this.add_sets_to_cart(product_set, current.find('input[name="add_pset_qty"]').val() || 1, product_ids, data_mode, order_data);
    },
    add_sets_to_cart: function(product_set_id, qty_id, product_ids, data_mode, order_data) {
        var self = this;
        ProductSets.prototype.blockUI_order();
        var add_sets_to_cart = ajax.jsonRpc("/shop/sets/cart/update_json", 'call', {
            'product_set_id': parseInt(product_set_id, 10),
            'set_qty': parseInt(qty_id, 10),
            'product_ids': product_ids,
            'display': false,
            'data_mode': data_mode,
            'partners': order_data,
        });
        // To add block page
        add_sets_to_cart.then(function(resp) {
            if (resp.warning) {
                $.unblockUI();
                if (! $('#data_warning').length) {
                    $('.my-job-section').prepend('<div class="mt16 alert alert-danger alert-dismissable" role="alert" id="data_warning"></div>');
                }
                var cart_alert = $('.my-job-section').parent().find('#data_warning');
                cart_alert.html('<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button> ' + resp.warning);
            }
           if (resp.display === true) {
               $('.my_cart_quantity').html(resp.cart_quantity || '<i class="fa fa-warning" /> ');
           }
        });
        add_sets_to_cart.fail(function (resp) {
            $.unblockUI();
            self.do_notify(_t('Sale order'),
                _.str.sprintf('Error when create sale order...'));
        });
        add_sets_to_cart.then(function (resp) {
            $.unblockUI();
            $('#panel-product-sets').empty(); // clear dat
            ProductSets.prototype.update_order_values(resp);
            ProductSets.prototype.update_order_view(resp); // update all data on sale order
        })
        return add_sets_to_cart;
    },
    redirect_no_sets: function() {
        window.location = '/shop';
    },
    blockUI_order: function () {
        $.blockUI({
            message:"<i class='fa fa-spinner fa-pulse fa-3x fa-fw'></i><h1>Sale order preparing ...</h1>",
            css: {
                border: 'none',
                borderRadius: '10px',
                padding: '15px',
                backgroundColor: '#fff',
                '-webkit-border-radius': '10px',
                '-moz-border-radius': '10px',
                opacity: .5,
                color: '#1d73aa'
            }
        });
    }
});

new ProductSets();

});
